"""Register CI-verified tree GLBs as viewer-only candidates in the sole object master.

Never approves quality, never edits 2D, never publishes to runtime.
"""
import hashlib
import json
import pathlib
import shutil
import struct
import sys

root = pathlib.Path(__file__).resolve().parents[1]
registry_path = root / "dev2-modules/objects/registry.json"
base = root / "dev2-modules/objects"
registry = json.loads(registry_path.read_text(encoding="utf-8"))
assert isinstance(registry.get("items"), list)
for species in ("broadleaf", "conifer"):
    source = pathlib.Path(sys.argv[1]) / species
    metadata = json.loads((source / (species + "-near-prototype.json")).read_text())
    glb = (source / (species + "-near-prototype.glb")).read_bytes()
    assert metadata["species"] == species
    assert metadata["approved"] is False and metadata["photorealismVerified"] is False
    assert metadata["triangles"] <= 20000
    assert struct.unpack_from("<4sII", glb) == (b"glTF", 2, len(glb))
    object_id = "NATURE_TREE_VOLUMETRIC_" + species.upper() + "_CANDIDATE"
    existing = [item for item in registry["items"] if item.get("id") == object_id]
    assert len(existing) <= 1, f"DUPLICATE_MASTER_ID: {object_id}"
    if existing:
        old = existing[0]
        assert old.get("status") == "candidate" and old.get("approved") is False, (
            f"REFUSE_OVERWRITE_GOOD_ASSET: {object_id}")
        assert old.get("registrationReady") is False, f"REFUSE_OVERWRITE_PLACEABLE_ASSET: {object_id}"
    destination = base / "unified/engine/candidates" / object_id
    destination.mkdir(parents=True, exist_ok=True)
    (destination / "candidate.glb").write_bytes(glb)
    shutil.copyfile(source / (species + "-near-prototype.json"), destination / "candidate.json")
    # Publish the actual Cycles renders alongside the candidate GLB for visual review.
    # These are evidence of rendering, NOT evidence of photoreal quality approval.
    review_images = {}
    for angle, label in ((0, "near"), (120, "mid"), (240, "far")):
        image = source / (species + "-near-" + str(angle) + ".png")
        if not image.is_file():
            raise FileNotFoundError(f"MISSING_CYCLES_REVIEW_IMAGE: {image}")
        data = image.read_bytes()
        assert data[:8] == bytes.fromhex("89504e470d0a1a0a") and len(data) > 2000
        assert struct.unpack_from(">II", data, 16) == (640, 640)
        shutil.copyfile(image, destination / (label + ".png"))
        review_images[label] = f"unified/engine/candidates/{object_id}/{label}.png"

    record = {
        "id": object_id,
        "name": "広葉樹（新形状・未合格）" if species == "broadleaf" else "針葉樹（新形状・未合格）",
        "categoryId": "map_tile",
        "domain": "map_tile",
        "active": False,
        "status": "candidate",
        "approved": False,
        "registrationReady": False,
        "viewerEnabled": True,
        "candidateModel": f"unified/engine/candidates/{object_id}/candidate.glb",
        "candidateMetadata": f"unified/engine/candidates/{object_id}/candidate.json",
        "candidateRevision": hashlib.sha256(glb).hexdigest(),
        "qualityReview": {"photorealistic": False, "geometry": False, "pbrMaterials": False,
                          "seams": False, "mobilePerformance": False,
                          "evidence": "CI prototype only; visual and mobile reviews pending"},
        "dimensions": metadata["dimensions"],
        "visualReview": "pending",
        "reviewImages": review_images,
        "source": "dev2-volumetric-trees.yml",
    }
    registry["items"] = [item for item in registry["items"] if item.get("id") != object_id]
    registry["items"].append(record)
    print("CANDIDATE_REGISTERED_VIEWER_ONLY", object_id, len(glb))
registry_path.write_text(json.dumps(registry, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
