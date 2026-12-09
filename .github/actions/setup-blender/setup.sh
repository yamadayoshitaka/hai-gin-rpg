#!/usr/bin/env bash
set -euo pipefail
version=4.5.3
root="$HOME/.cache/hai-gin/blender-$version"
bin="$root/blender/blender"
deps="$root/deps"
check() {
  local executable="$1" packages="$2"
  [[ -x "$executable" ]] || return 1
  BLENDER_DEPS="$packages" timeout 45s env -u LD_LIBRARY_PATH -u PYTHONHOME -u PYTHONPATH "$executable" -b --factory-startup --python-exit-code 1 --python-expr 'import os,sys; sys.path.insert(0,os.environ["BLENDER_DEPS"]); import bpy,numpy,scipy,PIL,skimage; assert bpy.app.version >= (4,0,0); bpy.ops.export_scene.gltf.get_rna_type(); print("BLENDER_RUNTIME_OK",bpy.app.version_string,sys.version,numpy.__version__,scipy.__version__)'
}
publish() {
  printf 'BLENDER_BIN=%s\nBLENDER_DEPS=%s\n' "$1" "$2" >> "$GITHUB_ENV"
  printf 'mode=%s\n' "$3" >> "$GITHUB_OUTPUT"
}
if [[ "$1" == detect ]]; then
  existing="$(command -v blender || true)"
  if [[ -n "$existing" ]] && check "$existing" /usr/lib/python3/dist-packages; then
    publish "$existing" /usr/lib/python3/dist-packages existing
    echo 'ready=true' >> "$GITHUB_OUTPUT"
  else
    echo 'ready=false' >> "$GITHUB_OUTPUT"
  fi
  exit 0
fi
if check "$bin" "$deps"; then
  publish "$bin" "$deps" restored
  exit 0
fi
# Cold or invalid cache. Official portable build avoids apt's many
# dependency downloads; verify release checksum before extracting.
mkdir -p "$root"
rm -rf "$root/blender" "$root/deps"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
archive="blender-$version-linux-x64.tar.xz"
base="https://download.blender.org/release/Blender4.5"
curl --fail --location --connect-timeout 15 --max-time 180 --retry 1 -o "$version.sha256" "$base/blender-$version.sha256"
curl --fail --location --connect-timeout 15 --max-time 240 --retry 1 -o "$archive" "$base/$archive"
awk -v f="$archive" '{n=$2; sub(/^\*/,"",n); if(n==f) print $1 "  " f}' "$version.sha256" > checksum.txt
test -s checksum.txt
sha256sum -c checksum.txt
mkdir -p "$root/blender"
timeout 120s tar -xJf "$archive" --strip-components=1 -C "$root/blender"
py="$(find "$root/blender/4.5/python/bin" -maxdepth 1 -type f -name 'python3.*' -print -quit)"
test -n "$py"; test -x "$py"
"$py" --version
if ! "$py" -m pip --version; then timeout 60s "$py" -m ensurepip --upgrade; fi
timeout 180s "$py" -m pip install --disable-pip-version-check --no-cache-dir --only-binary=:all: --timeout 20 --retries 2 --target "$deps" 'numpy==1.26.4' 'scipy==1.13.1' 'Pillow==11.1.0' 'scikit-image==0.24.0'
check "$bin" "$deps"
publish "$bin" "$deps" installed
