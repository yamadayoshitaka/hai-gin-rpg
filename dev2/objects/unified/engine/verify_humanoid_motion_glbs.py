#!/usr/bin/env python3
"""Validate generated diagnostic GLB animation clips without Blender dependencies."""
import argparse
import json
import struct
from pathlib import Path

EXPECTED = ("fall", "land", "down", "recover", "swim")

def inspect_glb(path):
    data = path.read_bytes()
    if len(data) < 20 or data[:4] != b"glTF" or struct.unpack_from("<I", data, 4)[0] != 2:
        raise ValueError(f"{path}: invalid GLB v2 header")
    if struct.unpack_from("<I", data, 8)[0] != len(data):
        raise ValueError(f"{path}: GLB length mismatch")
    chunk_len, chunk_type = struct.unpack_from("<II", data, 12)
    if chunk_type != 0x4E4F534A or 20 + chunk_len > len(data):
        raise ValueError(f"{path}: missing JSON chunk")
    doc = json.loads(data[20:20 + chunk_len])
    animations = doc.get("animations", [])
    return [(a.get("name"), len(a.get("channels", [])), len(a.get("samplers", []))) for a in animations]

def verify(directory):
    errors = []
    for name in EXPECTED:
        path = directory / f"{name}_motion_candidate.glb"
        if not path.is_file():
            errors.append(f"{name}: GLB missing")
            continue
        try:
            clips = inspect_glb(path)
            matches = [c for c in clips if c[0] == name and c[1] > 0 and c[2] > 0]
            if len(matches) != 1:
                errors.append(f"{name}: expected one nonempty named clip, got {clips}")
            if len(clips) != 1:
                errors.append(f"{name}: unexpected extra clips {clips}")
        except (ValueError, OSError, json.JSONDecodeError) as exc:
            errors.append(str(exc))
    contract = directory / "motion_contract.json"
    if not contract.is_file():
        errors.append("motion_contract.json missing")
    else:
        doc = json.loads(contract.read_text(encoding="utf-8"))
        ids = [a.get("clipName") for a in doc.get("actions", [])]
        if set(ids) != set(EXPECTED) or len(ids) != len(EXPECTED):
            errors.append(f"contract clip mismatch: {ids}")
        if doc.get("approved") is not False or doc.get("placementAllowed") is not False:
            errors.append("candidate approval safety violation")
    return errors

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    issues = verify(args.output)
    print(json.dumps({"passed": not issues, "issues": issues}, ensure_ascii=False))
    raise SystemExit(bool(issues))
