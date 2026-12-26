"""Validate reusable scan outputs; never grants visual approval."""
import argparse
import hashlib
import json
import struct
from pathlib import Path

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def inventory(root):
    return {p.relative_to(root).as_posix(): digest(p)
            for p in sorted(root.rglob("*")) if p.is_file()}

def main():
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("preview", type=Path)
    p.add_argument("--renderer", type=Path, required=True)
    p.add_argument("--manifest", type=Path, required=True)
    p.add_argument("--verify", action="store_true")
    p.add_argument("--parts", action="store_true")
    p.add_argument("--shard-index", type=int)
    p.add_argument("--shard-count", type=int)
    p.add_argument("--environment")
    a = p.parse_args()
    if (a.shard_index is None) != (a.shard_count is None):
        p.error("provide both shard identity parameters")
    strict = a.environment is not None
    if strict and a.shard_index is None:
        p.error("strict mode requires explicit shard identity")
    if not a.source.is_dir() or not a.preview.is_dir():
        raise SystemExit("MISSING_INPUT_DIRECTORY")
    if a.manifest.resolve().is_relative_to(a.preview.resolve()):
        raise SystemExit("MANIFEST_MUST_BE_OUTSIDE_PREVIEW")
    if a.parts:
        marker = json.loads((a.preview / "shard-complete.json").read_text())
        index, count = marker["index"], marker["count"]
        if not 0 <= index < count or marker.get("approved") is not False or marker.get("placementAllowed") is not False:
            raise SystemExit("INVALID_SHARD")
        if a.shard_index is not None and (index, count) != (a.shard_index, a.shard_count):
            raise SystemExit("WRONG_SHARD")
        parts = json.loads((a.preview / "source-parts.json").read_text())["parts"]
        required = ["shard-complete.json", "source-parts.json"]
        if strict and index < len(parts):
            required.append("individual-candidates/lod-metrics.json")
        for n in range(index, len(parts), count):
            base = f"individual-candidates/part-{n:03d}"
            for suffix in ("", "-lod0", "-lod1", "-lod2"):
                required.append(base + suffix + ".glb")
                required.extend(base + suffix + "-" + view + ".png" for view in ("front", "rear"))
    else:
        if a.shard_index is not None and (a.shard_index, a.shard_count) != (0, 1):
            raise SystemExit("WRONG_OVERALL_IDENTITY")
        required = ["review.json", "lod-metrics.json", "near.png", "mid.png", "far.png"]
        if strict:
            required.append("source-parts.json")
        for level in range(3):
            required.extend([f"lod{level}.glb", f"lod{level}-near.png", f"lod{level}-rear.png"])
        review = json.loads((a.preview / "review.json").read_text())
        if strict and (review.get("approved") is not False or review.get("placementAllowed") is not False):
            raise SystemExit("NOT_UNAPPROVED")
        if review.get("lodGenerated") is not True:
            raise SystemExit("INCOMPLETE_LOD")
    missing = [name for name in required if not (a.preview / name).is_file()]
    if missing:
        raise SystemExit("MISSING_OUTPUTS: " + ", ".join(missing))
    if strict:
        for name in required:
            path = a.preview / name
            if name.endswith(".glb"):
                with path.open("rb") as stream:
                    header = stream.read(12)
                if len(header) != 12 or struct.unpack("<4sII", header) != (b"glTF", 2, path.stat().st_size):
                    raise SystemExit("INVALID_GLB: " + name)
            elif name.endswith(".png"):
                with path.open("rb") as stream:
                    if stream.read(8) != b"\x89PNG\r\n\x1a\n":
                        raise SystemExit("INVALID_PNG: " + name)
            elif name.endswith(".json"):
                json.loads(path.read_text())
    record = {"schema": 2, "renderer": digest(a.renderer),
              "validator": digest(Path(__file__)), "environment": a.environment,
              "mode": "parts" if a.parts else "overall",
              "shardIndex": a.shard_index, "shardCount": a.shard_count,
              "source": inventory(a.source), "preview": inventory(a.preview),
              "approved": False, "placementAllowed": False}
    if a.verify:
        if json.loads(a.manifest.read_text()) != record:
            raise SystemExit("REUSE_HASH_MISMATCH")
        print("REUSE_INTEGRITY_VERIFIED")
    else:
        a.manifest.parent.mkdir(parents=True, exist_ok=True)
        a.manifest.write_text(json.dumps(record, indent=2))
        print("REUSE_MANIFEST_CREATED")

if __name__ == "__main__":
    main()
