"""Fail-closed validator for provisional common-terrain promotion.

Usage: python3 validate-common-terrain-promotion.py ARTIFACT_ROOT REGISTRY_JSON
Never mutates registry or approved assets.
"""
import hashlib
import json
import pathlib
import struct
import sys

def validate(root, registry_path):
    root = pathlib.Path(root)
    registry = json.loads(pathlib.Path(registry_path).read_text())
    by_id = {item["id"]: item for item in registry["items"]}
    assert len(by_id) == len(registry["items"]), "duplicate object IDs"
    target = by_id["P1_GRASS_SOIL_V1"]
    assert target["temporaryApproval"] is True and target["approved"] is False
    assert target["categoryId"] == "map_tile"
    assert target["collision"]["walkable"] is True
    # Soil/water is a different biome and must never be overwritten by the dry-grass/soil candidate.
    assert "P1_SOIL_WATER_V1" in by_id
    for surface in ("grass", "soil"):
        folder = root / surface
        manifest = json.loads((folder / "candidate-manifest.json").read_text())
        assert manifest["approved"] is False and manifest["placementReady"] is False
        assert all(manifest["surfaceInputs"].values()), surface
        assert len(manifest["assets"]) == 16, (surface, len(manifest["assets"]))
        for key, asset in manifest["assets"].items():
            file = folder / asset["file"]
            payload = file.read_bytes()
            assert len(payload) >= 12
            assert struct.unpack("<4sII", payload[:12]) == (b"glTF", 2, len(payload)), key
            assert hashlib.sha256(payload).hexdigest() == asset["sha256"], key
        for lod in ("near", "mid", "far"):
            assert "GRASS_VEGETATION_V1_" + lod in manifest["assets"]
            assert "COMMON_TERRAIN_COMPOSITE_" + lod in manifest["assets"]
        assert "COMMON_TERRAIN_BASE_V1" in manifest["assets"]
    # A terrain surface and vegetation are distinct GLBs: publishing only the base would drop vegetation.
    print("PASS: 32 GLBs, hashes, provisional registry and composite LOD assets verified")
    print("BLOCK: verify rendered composite geometry and registration references before changing activeModel")

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: validate-common-terrain-promotion.py ARTIFACT_ROOT REGISTRY_JSON")
    validate(sys.argv[1], sys.argv[2])
