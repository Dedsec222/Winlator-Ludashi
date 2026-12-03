#!/usr/bin/env bash
# Fetch the exact Maven artifact; verify published checksums and archive integrity.
set -euo pipefail
root="$RUNNER_TEMP/alien-robolectric-maven"
rel=org/robolectric/nativeruntime-dist-compat/1.0.16
dir="$root/$rel"
mkdir -p "$dir"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
bases=(
  https://repo.maven.apache.org/maven2
  https://maven-central.storage-download.googleapis.com/maven2
  https://repo1.maven.org/maven2
)
for ext in pom jar; do
  name="nativeruntime-dist-compat-1.0.16.$ext"
  ok=0
  for base in "${bases[@]}"; do
    url="$base/$rel/$name"
    for algo in sha512 sha256 sha1; do
      if ! curl -fsSL --connect-timeout 15 --max-time 45 "$url.$algo" -o "$scratch/check"; then
        continue
      fi
      expected="$(awk 'NR==1 {print $1}' "$scratch/check" | tr '[:upper:]' '[:lower:]')"
      case "$algo" in sha512) n=128;; sha256) n=64;; sha1) n=40;; esac
      if [[ ! "$expected" =~ ^[a-f0-9]+$ ]] || [ "${#expected}" -ne "$n" ]; then continue; fi
      if ! curl -fsSL --retry 2 --retry-delay 5 --connect-timeout 20 --max-time 240 "$url" -o "$scratch/$name"; then continue; fi
      if ! printf '%s  %s\n' "$expected" "$scratch/$name" | "${algo}sum" -c -; then
        echo "::warning::Checksum mismatch from $base for $name"
        continue
      fi
      if [ "$ext" = jar ]; then
        unzip -tq "$scratch/$name" >/dev/null || continue
      else
        python3 - "$scratch/$name" <<'PY'
import sys, xml.etree.ElementTree as ET
p=ET.parse(sys.argv[1]).getroot()
ns={'m':'http://maven.apache.org/POM/4.0.0'}
assert p.findtext('m:artifactId',namespaces=ns)=='nativeruntime-dist-compat'
assert p.findtext('m:version',namespaces=ns)=='1.0.16'
PY
      fi
      mv "$scratch/$name" "$dir/$name"
      echo "Verified $name ($algo) from $base"
      ok=1
      break
    done
    [ "$ok" -eq 0 ] || break
  done
  if [ "$ok" -ne 1 ]; then
    echo "::error::Could not retrieve verified Robolectric $name from Maven Central endpoints"
    exit 1
  fi
done
echo "ALIEN_ROBOLECTRIC_MIRROR=$root" >> "$GITHUB_ENV"
