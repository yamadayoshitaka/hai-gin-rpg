#!/usr/bin/env python3
"""Register existing DEV2 PBR textures from the user-uploaded ZIP, without changing registry IDs."""
from pathlib import Path
import json, zipfile, sys, hashlib
ROOT=Path(__file__).resolve().parents[1]
archive=ROOT/"silver_reign_pbr_candidates.zip"
registry=ROOT/"dev2/objects/registry.json"
if not archive.is_file() or not registry.is_file():
    sys.exit("Required ZIP or DEV2 registry missing")
items=json.loads(registry.read_text(encoding="utf-8"))["items"]
paths=set()
for item in items:
    if item.get("assetType")=="pbr_surface":
        paths.update(item.get("pbrMaps",{}).values())
expected={p for p in paths if p.startswith("map-tiles/terrain-pbr/")}
if len(expected)!=30:
    sys.exit(f"Expected 30 unique registered PBR paths; found {len(expected)}")
with zipfile.ZipFile(archive) as z:
    candidates={}
    for entry in z.infolist():
        if entry.is_dir() or not entry.filename.lower().endswith((".webp",".png")):
            continue
        basename=Path(entry.filename).name
        if basename in candidates:
            sys.exit(f"Ambiguous ZIP basename: {basename}")
        candidates[basename]=entry
    expected_names={Path(p).name for p in expected}
    if len(candidates)!=30 or set(candidates)!=expected_names:
        sys.exit(f"ZIP mismatch: missing={sorted(expected_names-set(candidates))}; extra={sorted(set(candidates)-expected_names)}")
    for relative in sorted(expected):
        target=ROOT/"dev2"/relative
        if not target.is_file():
            sys.exit(f"Registered target missing: {target}")
        data=z.read(candidates[target.name])
        if len(data)<100:
            sys.exit(f"Candidate empty or too small: {target.name}")
        if target.suffix==".webp" and data[0:4]!=b"RIFF":
            sys.exit(f"Invalid WebP header: {target.name}")
        if target.suffix==".png" and not data.startswith(b"\\x89PNG\\r\\n\\x1a\\n"):
            sys.exit(f"Invalid PNG header: {target.name}")
        target.write_bytes(data)
        print(f"REGISTERED {relative}: {len(data)} bytes sha256={hashlib.sha256(data).hexdigest()[:12]}")
print("PASS: 30 existing PBR images replaced; registry IDs untouched.")
