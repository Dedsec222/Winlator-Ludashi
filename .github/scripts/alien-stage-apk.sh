#!/usr/bin/env bash
set -euo pipefail
: "${GITHUB_REPOSITORY:?}" "${ALIEN_TURNIP_RUN:?A successful ALIEN Turnip run is required}"
[[ "$ALIEN_TURNIP_RUN" =~ ^[0-9]+$ ]]
stage="$(mktemp -d)"
trap 'rm -rf "$stage"' EXIT
verify_run() {
  local run="$1" name="$2"
  gh run view "$run" --repo "$GITHUB_REPOSITORY" --json conclusion,workflowName,headBranch |
    python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["conclusion"]=="success" and d["workflowName"]==sys.argv[1] and d["headBranch"]=="alien-ludashi-integration",d' "$name"
}
verify_run 47092075466 'ALIEN verified component staging'
verify_run "$ALIEN_TURNIP_RUN" 'ALIEN Turnip Gen8 driver build'
gh run download 47092075466 --repo "$GITHUB_REPOSITORY" --name ALIEN-staged-components --dir "$stage/components"
gh run download "$ALIEN_TURNIP_RUN" --repo "$GITHUB_REPOSITORY" --name ALIEN-Turnip-Gen8-1 --dir "$stage/turnip"
(cd "$stage/components"; sha256sum -c SHA256SUMS)
(cd "$stage/turnip"; sha256sum -c SHA256SUMS)
install -Dm644 "$stage/components/assets/alien/wine-runtime.wcp.xz" app/src/main/assets/alien/wine-runtime.wcp.xz
mkdir "$stage/driver"
python3 - "$stage/turnip/ALIEN-Turnip-Gen8-1.zip" "$stage/driver" <<'PY'
import zipfile,sys,json,pathlib
with zipfile.ZipFile(sys.argv[1]) as z:
    expected={"meta.json","libvulkan_freedreno.so"}
    assert set(z.namelist()) == expected
    assert z.testzip() is None
    meta=json.loads(z.read("meta.json"))
    assert meta["libraryName"]=="libvulkan_freedreno.so"
    assert meta["name"]=="ALIEN Turnip Gen8 1"
    assert z.read("libvulkan_freedreno.so")[:4]==b"\x7fELF"
    for name in expected:
        pathlib.Path(sys.argv[2],name).write_bytes(z.read(name))
PY
tar --zstd -cf app/src/main/assets/graphics_driver/adrenotools-alien-gen8-1.tzst -C "$stage/driver" meta.json libvulkan_freedreno.so
verify_run 47089192763 'ALIEN Darner shader preload source build'
gh run download 47089192763 --repo "$GITHUB_REPOSITORY" --name ALIEN-Darner-preload --dir "$stage/darner"
python3 - "$stage" <<'PY'
import hashlib,pathlib,sys,tarfile
root=pathlib.Path(sys.argv[1])
assets=pathlib.Path("app/src/main/assets/alien")
exe=root/"darner/darner.exe"
expected=(root/"darner/darner-sha256.txt").read_text().strip().lower()
assert hashlib.sha256(exe.read_bytes()).hexdigest()==expected
assert exe.read_bytes()[:2]==b"MZ"
(assets/"darner.exe").write_bytes(exe.read_bytes())
fex=assets/"fex"
fex.mkdir(exist_ok=True)
wanted={"libarm64ecfex.dll","libwow64fex.dll","FEXOfflineCompiler64.exe","FEXOfflineCompiler32.exe"}
with tarfile.open(root/"components/components/alien-fex.wcp","r:xz") as tar:
    found=set()
    for m in tar:
        path=pathlib.PurePosixPath(m.name)
        if path.name not in wanted: continue
        assert m.isfile() and path.parent.name=="system32" and path.name not in found and 0<m.size<100*1024*1024
        data=tar.extractfile(m).read()
        assert data[:2]==b"MZ" and len(data)==m.size
        (fex/path.name).write_bytes(data)
        found.add(path.name)
    assert found==wanted,found
PY
echo "Verified Wine, Turnip, FEX PE files and Darner staged for ALIEN APK."
