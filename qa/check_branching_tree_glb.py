#!/usr/bin/env python3
"""Validate isolated DEV2 branching-tree GLBs, including actual glTF payloads."""
import json
import struct
import sys
from pathlib import Path

root = Path(sys.argv[1])
manifest = json.loads((root / "tree-manifest.json").read_text())
assert manifest["approved"] is False and manifest["registryMutation"] is False
models = manifest["models"]
assert {(m["name"], m["lod"]) for m in models} == {
    (s, lod) for s in ("broadleaf_tree", "conifer_tree") for lod in ("near", "mid", "far")
}
for model in models:
    path = root / model["file"]
    data = path.read_bytes()
    magic, version, total = struct.unpack_from("<4sII", data)
    assert (magic, version, total) == (b"glTF", 2, len(data)), path
    chunk_length, chunk_type = struct.unpack_from("<I4s", data, 12)
    assert chunk_type == b"JSON" and chunk_length > 0
    gltf = json.loads(data[20:20 + chunk_length])
    assert gltf["asset"]["version"] == "2.0"
    meshes = gltf.get("meshes", [])
    assert meshes and gltf.get("accessors") and gltf.get("bufferViews")
    materials = gltf.get("materials", [])
    assert materials, (path, "missing exported materials")
    assert any("pbrMetallicRoughness" in mat for mat in materials), (path, "missing glTF PBR")
    for mesh in meshes:
        for primitive in mesh["primitives"]:
            attributes = primitive["attributes"]
            assert "POSITION" in attributes and "NORMAL" in attributes
            assert isinstance(primitive.get("material"), int) and 0 <= primitive["material"] < len(materials)
            if "indices" in primitive:
                accessor = gltf["accessors"][primitive["indices"]]
                assert accessor["count"] > 0 and accessor["count"] % 3 == 0
    assert model["triangles"] > 0
baseline_triangles = {"near": 8388, "mid": 1748, "far": 692}
for species in ("broadleaf_tree", "conifer_tree"):
    lods = {m["lod"]: m["triangles"] for m in models if m["name"] == species}
    assert lods["near"] > lods["mid"] > lods["far"], (species, lods)
    assert lods == baseline_triangles, (species, "adopted visual geometry changed", lods)
print("PASS: six isolated GLBs have exported PBR materials, normals, valid mesh references and descending LOD")
