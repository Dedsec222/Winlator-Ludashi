#!/usr/bin/env python3
"""Audit exact staged Wine archive, produce a separate guarded slim candidate."""
import collections, hashlib, io, json, pathlib, struct, subprocess, sys, tarfile, tempfile
src,out=map(pathlib.Path,sys.argv[1:3])
out.mkdir(parents=True,exist_ok=True)
def pe_info(p):
    d=p.read_bytes()
    if d[:2]!=b"MZ": raise ValueError("not PE")
    off=struct.unpack_from("<I",d,60)[0]
    if d[off:off+4]!=b"PE\0\0": raise ValueError("not PE")
    machine,count=struct.unpack_from("<HH",d,off+4)
    size=struct.unpack_from("<H",d,off+20)[0]
    opt=off+24
    header=d[opt:opt+size]
    magic=struct.unpack_from("<H",header)[0]
    dirs=96 if magic==0x10b else 112 if magic==0x20b else None
    if dirs is None: raise ValueError("unknown PE")
    directories=tuple(header[i:i+8] for i in range(dirs,len(header)-7,8) if i!=dirs+6*8)
    fields=(header[0:2],header[16:20],header[24:40],header[68:72],directories)
    sections=[]
    for n in range(count):
        sec=opt+size+40*n
        name,vs,va,raw,ptr=struct.unpack_from("<8sIIII",d,sec)
        flags=struct.unpack_from("<I",d,sec+36)[0]
        if (name.startswith(b".debug") or name.startswith(b"/")) and not flags & 0xe0000000: continue
        if ptr+raw>len(d): raise ValueError("truncated section")
        sections.append((name,vs,va,raw,flags,hashlib.sha256(d[ptr:ptr+raw]).hexdigest()))
    return machine,fields,sections
def inventory(tar):
    groups=collections.Counter(); top=[]; total=0
    for m in tar:
        if not m.isfile(): continue
        total+=m.size
        groups["/".join(pathlib.PurePosixPath(m.name).parts[:4])]+=m.size
        top.append((m.size,m.name))
    return {"logical_bytes":total,"largest":sorted(top,reverse=True)[:30],"groups":groups.most_common(30)}
report={"stripped":[],"prefix":None}
with tarfile.open(src,"r:xz") as t: report["original"]=inventory(t)
dst=out/"ALIEN-wine-12.0-slim-candidate.wcp.xz"
with tempfile.TemporaryDirectory() as tmp:
    root=pathlib.Path(tmp)
    with tarfile.open(src,"r:xz") as old,tarfile.open(dst,"w:xz",preset=3) as new:
        for m in old:
            if not m.isfile():
                new.addfile(m); continue
            f=old.extractfile(m)
            if m.name.endswith("prefixPack.txz"):
                prefix=root/"prefix.txz"; prefix.write_bytes(f.read())
                with tarfile.open(prefix,"r:xz") as t: report["prefix"]=inventory(t)
                with prefix.open("rb") as inp: new.addfile(m,inp)
                continue
            if "/wine/" in m.name and "-windows/" in m.name and m.size>2*1024*1024 and m.name.lower().endswith((".dll",".exe")):
                data=f.read()
                a=root/"original.pe"; b=root/"stripped.pe"; a.write_bytes(data)
                try:
                    before=pe_info(a)
                    subprocess.run(["llvm-strip","--strip-debug","-o",str(b),str(a)],check=True,capture_output=True)
                    if b.stat().st_size<m.size and pe_info(b)==before:
                        stripped=b.read_bytes()
                        report["stripped"].append([m.name,m.size,len(stripped)])
                        m.size=len(stripped); m.pax_headers.pop("size",None)
                        new.addfile(m,io.BytesIO(stripped)); continue
                except (ValueError,struct.error,subprocess.SubprocessError,OSError):
                    pass
                new.addfile(m,io.BytesIO(data))
            else:
                new.addfile(m,f)
with tarfile.open(dst,"r:xz") as t: report["candidate"]=inventory(t)
report["saved_logical_bytes"]=report["original"]["logical_bytes"]-report["candidate"]["logical_bytes"]
(out/"storage-audit.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report,indent=2))
if not report["stripped"]: dst.unlink()
else:
    with dst.open("rb") as f: digest=hashlib.file_digest(f,"sha256").hexdigest()
    (out/"SHA256SUMS").write_text(digest+"  "+dst.name+"\n")
