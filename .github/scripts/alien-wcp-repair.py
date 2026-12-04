#!/usr/bin/env python3
"""Repair directory entries in existing source-built WCPs without recompilation."""
import io, json, tarfile, hashlib, sys
from pathlib import Path, PurePosixPath
def repair(src, dst):
    dst.parent.mkdir(parents=True,exist_ok=True)
    seen=set()
    with tarfile.open(src,"r:xz") as old, tarfile.open(dst,"w:xz",format=tarfile.USTAR_FORMAT,preset=3) as new:
        for m in old:
            p=PurePosixPath(m.name)
            if p.is_absolute() or ".." in p.parts or not m.isfile() and not m.isdir():
                raise ValueError(m.name)
            for directory in reversed(p.parents):
                name=str(directory)
                if name=="." or name in seen: continue
                d=tarfile.TarInfo(name); d.type=tarfile.DIRTYPE; d.mode=0o755
                new.addfile(d); seen.add(name)
            if m.isdir():
                if str(p) not in seen:
                    new.addfile(m); seen.add(str(p))
            else:
                new.addfile(m,old.extractfile(m))
    # Reproduce the Android extractor's no-implicit-parent behavior.
    dirs={"."}
    with tarfile.open(dst,"r:xz") as new:
        for m in new:
            assert str(PurePosixPath(m.name).parent) in dirs, m.name
            if m.isdir(): dirs.add(m.name.rstrip("/"))
    with tarfile.open(src,"r:xz") as old, tarfile.open(dst,"r:xz") as new:
        for m in old:
            if m.isfile():
                assert hashlib.sha256(old.extractfile(m).read()).digest()==hashlib.sha256(new.extractfile(m.name).read()).digest(),m.name
        profile=json.load(new.extractfile("profile.json"))
        for f in profile["files"]: assert new.getmember(f["source"]).isfile()
    print("Verified directory order and byte-identical files:",dst)
if __name__=="__main__":
    repair(Path(sys.argv[1]),Path(sys.argv[2]))
