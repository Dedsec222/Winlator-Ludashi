#!/usr/bin/env python3
"""Create Winlator WCPs from verified upstream Windows PE release binaries."""
import argparse
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import struct
import tarfile

SPECS = {
    "dxvk-3.2": ("DXVK", "3.2-alien-test", "17449ed21602377971289eb2984750699825ac1bac3bbfa2426b2bba0f355692",
                 {"d3d9.dll", "d3d10core.dll", "d3d11.dll", "dxgi.dll"}, {"d3d8.dll", "d3d10.dll", "d3d10_1.dll"}),
    "dxvk-2.7.1": ("DXVK", "2.7.1-alien-test", "d85ce7c79f57ecd765aaa1b9e7007cb875e6fde9f6d331df799bce73d513ce87",
                   {"d3d9.dll", "d3d10core.dll", "d3d11.dll", "dxgi.dll"}, {"d3d8.dll", "d3d10.dll", "d3d10_1.dll"}),
    "vkd3d-proton-3.2": ("VKD3D", "3.2-alien-test", "48c7bec7ce0846d045d97998a66a9d1a34bc7643ef6dae75a3cb81e810d08d9b",
                          {"d3d12.dll", "d3d12core.dll"}, set()),
}

def pe_machine(data):
    if len(data) < 64 or data[:2] != b"MZ":
        raise ValueError("invalid DOS signature")
    offset, = struct.unpack_from("<I", data, 0x3c)
    if offset < 64 or offset + 24 > len(data) or data[offset:offset+4] != b"PE\0\0":
        raise ValueError("invalid PE signature")
    machine, = struct.unpack_from("<H", data, offset + 4)
    characteristics, = struct.unpack_from("<H", data, offset + 22)
    if not characteristics & 0x2000:
        raise ValueError("PE is not a DLL")
    return machine

def package(key, archive, output):
    kind, version, expected, required, optional = SPECS[key]
    digest = hashlib.file_digest(archive.open("rb"), "sha256").hexdigest()
    if digest != expected:
        raise ValueError(f"{key}: upstream SHA256 mismatch")
    # Ubuntu's tar/zstd prepares uncompressed input for VKD3D separately.
    source = archive
    if archive.name.endswith(".zst"):
        import subprocess, tempfile
        temp = tempfile.TemporaryDirectory()
        source = Path(temp.name) / "upstream.tar"
        with source.open("wb") as stream:
            subprocess.run(["zstd", "-d", "-c", str(archive)], check=True, stdout=stream)
    else:
        temp = None
    dlls, notices = {}, {}
    try:
        with tarfile.open(source, "r:*") as tar:
            for member in tar:
                if not member.isfile():
                    continue
                name = PurePosixPath(member.name)
                lower = name.name.lower()
                if lower.startswith(("license", "copying")):
                    notices[lower] = tar.extractfile(member).read()
                if lower not in required | optional:
                    continue
                if member.size > 128 * 1024 * 1024:
                    raise ValueError("oversized DLL")
                data = tar.extractfile(member).read()
                machine = pe_machine(data)
                arch = {0x8664: "x64", 0x14c: "x86"}.get(machine)
                if arch is None:
                    continue
                identity = (arch, lower)
                if identity in dlls:
                    if dlls[identity] != data:
                        raise ValueError(f"conflicting DLL {identity}")
                    continue
                dlls[identity] = data
        for arch in ("x64", "x86"):
            present = {name for a, name in dlls if a == arch}
            if arch == "x64" or present:
                if not required <= present:
                    raise ValueError(f"{key} {arch}: missing {required - present}")
        if not notices:
            raise ValueError(f"{key}: no upstream license notice")
        files = []
        for arch, name in sorted(dlls):
            directory = "system32" if arch == "x64" else "syswow64"
            files.append({"source": f"{arch}/{name}", "target": "$" + "{" + directory + "}/" + name})
        profile = {
            "type": kind, "versionName": version, "versionCode": 1,
            "description": f"ALIEN test package: unmodified upstream {key}; x86/x64 PE; not native ARM64EC",
            "files": files,
        }
        output.mkdir(parents=True, exist_ok=True)
        result = output / f"ALIEN-{key}.wcp"
        with tarfile.open(result, "w:xz", preset=3) as tar:
            def add(name, data):
                info = tarfile.TarInfo(name)
                info.size = len(data)
                info.mode = 0o644
                tar.addfile(info, io.BytesIO(data))
            add("profile.json", json.dumps(profile, indent=2).encode())
            for (arch, name), data in sorted(dlls.items()):
                add(f"{arch}/{name}", data)
            for name, data in sorted(notices.items()):
                add(f"licenses/{name}", data)
        with tarfile.open(result, "r:xz") as tar:
            assert json.load(tar.extractfile("profile.json")) == profile
            for (arch, name), data in dlls.items():
                assert tar.extractfile(f"{arch}/{name}").read() == data
        print(f"Verified {result}: {len(dlls)} DLLs; architecture(s): {sorted({a for a,n in dlls})}")
    finally:
        if temp:
            temp.cleanup()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("key", choices=SPECS)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    package(args.key, args.archive, args.output)
