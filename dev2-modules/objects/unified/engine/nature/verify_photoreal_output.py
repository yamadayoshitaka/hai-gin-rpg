"""Evidence-only QA for photoscanned PBR GLB candidates. Never issues approval.

All outputs are provisional until genuine visual and device inspection.
"""
import argparse
import hashlib
import json
import struct
from pathlib import Path

LOD = ("near", "mid", "far")


def inspect_glb(path):
    raw = Path(path).read_bytes()
    if len(raw) < 36 or raw[:4] != b"glTF":
        raise ValueError("INVALID_GLTF_MAGIC")
    version, length = struct.unpack_from("<II", raw, 4)
    if version != 2 or length != len(raw):
        raise ValueError("INVALID_GLTF_HEADER")
    json_len, chunk_type = struct.unpack_from("<II", raw, 12)
    if chunk_type != 0x4E4F534A:
        raise ValueError("MISSING_GLTF_JSON")
    data = json.loads(raw[20:20 + json_len])
    indices = data.get("accessors", [])
    triangles = 0
    for mesh in data.get("meshes", []):
        for prim in mesh.get("primitives", []):
            if prim.get("mode", 4) != 4:
                raise ValueError("UNEXPECTED_GLTF_PRIMITIVE_TYPE")
            index = prim.get("indices")
            if index is not None:
                count = indices[index]["count"]
            else:
                pos_index = prim.get("attributes", {}).get("POSITION")
                if pos_index is None:
                    raise ValueError("MISSING_MESH_POSITION")
                count = indices[pos_index]["count"]
            if count % 3:
                raise ValueError("NOT_TRIANGULATED")
            triangles += count // 3
    if triangles < 100:
        raise ValueError("EMPTY_OR_TINY_MESH")
    return {"triangles": triangles, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "materials": len(data.get("materials", [])),
            "meshes": len(data.get("meshes", []))}


def inspect_png(path):
    raw = Path(path).read_bytes()
    if len(raw) < 5000 or raw[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("MISSING_REAL_PNG_RENDER")
    w, h = struct.unpack_from(">II", raw, 16)
    if w < 480 or h < 320:
        raise ValueError("RENDER_TOO_SMALL")
    return {"width": w, "height": h, "bytes": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest()}


def verify(folder):
    folder = Path(folder)
    summary = {}
    review = json.loads((folder / "candidate-review.json").read_text())
    for flag in ("approved", "placementAllowed", "registrationReady"):
        if review.get(flag) is not False:
            raise ValueError("UNSAFE_APPROVAL_FLAG:" + flag)
    for lod in LOD:
        summary[lod] = {"glb": inspect_glb(folder / (lod + ".glb")),
                        "render": inspect_png(folder / (lod + ".png"))}
    t = [summary[l]["glb"]["triangles"] for l in LOD]
    if not t[0] > t[1] > t[2]:
        raise ValueError("INVALID_LOD_TRIANGLE_ORDER:" + repr(t))
    if summary["near"]["glb"]["bytes"] > 24_000_000:
        raise ValueError("GLB_TOO_LARGE_FOR_MOBILE_CANDIDATE")
    if len({summary[l]["render"]["sha256"] for l in LOD}) != 3:
        raise ValueError("DUPLICATE_REVIEW_IMAGES")
    if review.get("category") == "forestfloor":
        detail = inspect_png(folder / "detail.png")
        if detail["sha256"] in {summary[l]["render"]["sha256"] for l in LOD}:
            raise ValueError("DETAIL_RENDER_DUPLICATES_LOD_IMAGE")
        summary["detail"] = detail
    summary["quality"] = "UNAPPROVED_VISUAL_AND_DEVICE_REVIEW_REQUIRED"
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True)
    parser.add_argument("--output", required=True)
    options = parser.parse_args()
    result = verify(options.input)
    dest = Path(options.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, indent=2) + "\n")
    print("GLB_TRIANGLES_LOD_PNG_EVIDENCE_OK; NO_PHOTOREAL_APPROVAL")
