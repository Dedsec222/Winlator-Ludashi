#!/usr/bin/env bash
set -euo pipefail
# Exact SDK artifacts used by Robolectric 4.14.1 and the project's test matrix.
versions=(
  9-robolectric-4913185-2-i7
  12.1-robolectric-8229987-i7
  13-robolectric-9030017-i7
  14-robolectric-10818077-i7
  15-robolectric-12650502-i7
)
bases=(
  https://maven-central.storage-download.googleapis.com/maven2
  https://repo.maven.apache.org/maven2
  https://repo1.maven.org/maven2
)
artifact=android-all-instrumented
root="$HOME/.m2/repository/org/robolectric/$artifact"
offline="${RUNNER_TEMP:-/tmp}/ludashi-robolectric-sdk"
mkdir -p "$root" "$offline"
scratch="$(mktemp -d)"
trap 'rm -rf "$scratch"' EXIT
valid() {
  local file="$1" check="$2" expected
  [ -s "$file" ] && [ -s "$check" ] || return 1
  expected="$(awk 'NR==1 {print tolower($1)}' "$check")"
  [[ "$expected" =~ ^[a-f0-9]{128}$ ]] || return 1
  printf '%s  %s\n' "$expected" "$file" | sha512sum -c -
}
for version in "${versions[@]}"; do
  dir="$root/$version"
  rel="org/robolectric/$artifact/$version"
  mkdir -p "$dir"
  name="$artifact-$version.jar"
  if ! valid "$dir/$name" "$dir/$name.sha512"; then
    ok=0
    for base in "${bases[@]}"; do
      url="$base/$rel/$name"
      if curl -fsSL --connect-timeout 15 --max-time 40 "$url.sha512" -o "$scratch/check" &&
         curl -fsSL --retry 2 --retry-delay 5 --connect-timeout 20 --max-time 240 "$url" -o "$scratch/sdk.jar" &&
         valid "$scratch/sdk.jar" "$scratch/check" &&
         unzip -tq "$scratch/sdk.jar" >/dev/null; then
        mv "$scratch/sdk.jar" "$dir/$name"
        mv "$scratch/check" "$dir/$name.sha512"
        ok=1
        break
      fi
      rm -f "$scratch/sdk.jar" "$scratch/check"
    done
    if [ "$ok" != 1 ]; then
      echo "::error::Unable to retrieve checksum-verified Robolectric SDK $version"
      exit 1
    fi
  fi
  ln -sfn "$dir/$name" "$offline/$name"
  echo "Verified SDK: $version"
done
if [ -n "${GITHUB_ENV:-}" ]; then
  echo "ROBOLECTRIC_PREPARED_SDK_DIR=$offline" >> "$GITHUB_ENV"
fi
