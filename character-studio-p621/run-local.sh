#!/usr/bin/env bash
# Local Linux CPU runner. Run from repository root after installing Blender,
# Python 3.11 + numpy scipy pillow opencv-python-headless, and optional Open JTalk.
# Intake is the directory produced by prepare.py using registered source assets.
set -euo pipefail
intake=$(realpath "${1:?prepared intake directory}")
out=$(realpath -m "${2:?output directory}")
mkdir -p "$out"
cp "$intake/request.json" "$intake/"*-reference.png "$out/"
python character-studio-p621/reference_cpu.py "$intake" "$out"
# Only use a real registered head and hair; do not silently manufacture voxel garbage.
test -s "$intake/head.glb"
test -s "$intake/legacy-hair.glb"
test ! -e "$out/hair.glb"
"${BLENDER_BIN:-blender}" -b -t "${CPU_THREADS:-4}" --factory-startup --python-exit-code 1 --python character-studio-p621/build.py -- "$intake" "$out"
python character-studio-p621/speech.py "$intake" "$out"
"${BLENDER_BIN:-blender}" -b -t "${CPU_THREADS:-4}" --factory-startup --python-exit-code 1 --python character-studio-p621/render_cpu.py -- "$out"
echo 'Preview only: no automatic visual approval or game registration.'
