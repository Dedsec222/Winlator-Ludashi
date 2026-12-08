#!/usr/bin/env python3
"""Package freshly compiled x64 Windows DLLs; never relabel upstream archives."""
import sys, json, tarfile, io, hashlib, importlib.util
from pathlib import Path
kind, variant = sys.argv[1:3]
if kind != "vkd3d" or variant not in {"control", "patched", "optimized", "lto", "profile"}:
    raise SystemExit("Unsupported IRON FIST build variant")
source, build, out = map(Path, sys.argv[3:])
spec = importlib.util.spec_from_file_location("validator", Path(__file__).with_name("alien-graphics-components.py"))
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)
wanted = {"dxvk": {"dxgi.dll","d3d11.dll","d3d10core.dll","d3d9.dll"}, "vkd3d": {"d3d12.dll","d3d12core.dll"}}[kind]
optional = {"d3d8.dll","d3d10.dll","d3d10_1.dll"} if kind == "dxvk" else set()
dlls = {}
for p in build.glob("x64/*.dll"):
    if p.name.lower() in wanted | optional:
        data = p.read_bytes()
        if validator.pe_machine(data) != 0x8664:
            raise ValueError(f"Not AMD64 PE DLL: {p}")
        dlls[p.name.lower()] = data
if not wanted <= dlls.keys():
    raise ValueError(f"Missing compiled DLLs: {wanted - dlls.keys()}")
out.mkdir(parents=True, exist_ok=True)
profile = {"type": "DXVK" if kind == "dxvk" else "VKD3D", "versionName":f"3.2-alien-iron-fist-v4-{variant}","versionCode":4,
"description":"IRON FIST V4 x64 A/B experiment; use in a dedicated 64-bit container",
"files":[{"source":"x64/"+n,"target":"$"+"{system32}/"+n} for n in sorted(dlls)]}
target = out / f"ALIEN-{kind}-iron-fist-v4-{variant}.wcp"
def add(tar, name, data):
    info = tarfile.TarInfo(name)
    info.size = len(data)
    info.mode = 0o644
    tar.addfile(info, io.BytesIO(data))
with tarfile.open(target,"w:xz",preset=3,format=tarfile.USTAR_FORMAT) as tar:
    # Android TarCompressorUtils creates directories only on explicit TAR entries.
    for directory in ("x64", "licenses"):
        info = tarfile.TarInfo(directory)
        info.type = tarfile.DIRTYPE
        info.mode = 0o755
        tar.addfile(info)
    add(tar,"profile.json",json.dumps(profile,indent=2).encode())
    for n,data in sorted(dlls.items()):
        add(tar,"x64/"+n,data)
    licenses = [p for p in (source/"LICENSE",source/"COPYING") if p.is_file()]
    if not licenses:
        raise ValueError("Missing upstream license")
    for p in licenses:
        add(tar,"licenses/"+p.name,p.read_bytes())
with tarfile.open(target,"r:xz") as tar:
    assert json.load(tar.extractfile("profile.json")) == profile
    for n,data in dlls.items():
        assert tar.extractfile("x64/"+n).read() == data
print("Validated source-built WCP",target,hashlib.sha256(target.read_bytes()).hexdigest())
