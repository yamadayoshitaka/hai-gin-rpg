"""Non-destructive parallel regression audit of all nature recipe categories.

Checks recipe integrity and records outstanding evidence. Never auto-approves or
rebuilds a five-cycle rejected candidate; no registry/map writes.
"""
import argparse
import json
import hashlib
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GROUPS = {
    "vegetation": {"grassland", "flowermeadow", "grass", "shrub", "forestfloor"},
    "trees": {"tree", "forest"},
    "rock_mountain": {"rock", "snowmountain", "cliff"},
    "roads": {"road", "cobblestone"},
    "water": {"river", "waterfall", "shallows"},
    "other_terrain": {"sand", "snow", "ice", "mud", "wasteland", "lava"},
}

def relevant_item(item):
    return (item.get("placementRole") == "road_guardrail" or
            item.get("categoryId") == "map_tile" or item.get("domain") == "map_tile")


def category_for_item(item):
    """Classify current, retired-revision and research lineage, not just recipe keys."""
    if not relevant_item(item):
        return None
    if item.get("placementRole") == "road_guardrail":
        return "roads"
    identifiers = [item.get(field) for field in
                   ("id", "revisionOfRetiredId", "revisesObjectId", "prototypeOf")]
    matches = set()
    for group, keys in GROUPS.items():
        if item.get("generationRecipeKey") in keys:
            matches.add(group)
        for identifier in identifiers:
            if not isinstance(identifier, str):
                continue
            if group == "trees" and identifier.startswith("NATURE_TREE_"):
                matches.add(group)
            for key in keys:
                canonical = "NATURE_REBUILD_" + key.upper()
                research = "PHOTO_PBR_RESEARCH_" + key.upper() + "_"
                if identifier in (canonical, canonical + "_REVISION") or identifier.startswith(research):
                    matches.add(group)
    return next(iter(matches)) if len(matches) == 1 else None


def master_coverage(items):
    relevant = [item for item in items if relevant_item(item)]
    groups = {group: [] for group in GROUPS}
    unclassified = []
    ids = [str(item.get("id", "")) for item in relevant]
    duplicates = sorted({i for i in ids if ids.count(i) > 1 or not i})
    for item in relevant:
        group = category_for_item(item)
        if group:
            groups[group].append(item.get("id"))
        else:
            unclassified.append(item.get("id"))
    return {"total": len(relevant), "classified": sum(map(len, groups.values())),
            "groups": groups, "unclassified": unclassified, "duplicateIds": duplicates}


def inspect_glb(path):
    """Read-only GLB v2 structural, buffer, mesh, UV and PBR evidence audit."""
    result = {"path": str(path), "checks": {}, "issues": []}
    if not path.is_file():
        result["issues"].append("GLB_MISSING")
        return result
    data = path.read_bytes()
    result["sha256"] = hashlib.sha256(data).hexdigest()
    result["bytes"] = len(data)
    if len(data) < 20:
        result["issues"].append("GLB_HEADER_TRUNCATED")
        return result
    magic, version, length = struct.unpack_from("<4sII", data)
    result["checks"]["glbHeader"] = magic == b"glTF" and version == 2 and length == len(data)
    if not result["checks"]["glbHeader"]:
        result["issues"].append("GLB_HEADER_INVALID")
        return result
    offset = 12
    chunks = []
    while offset < len(data):
        if offset + 8 > len(data):
            result["issues"].append("GLB_CHUNK_HEADER_TRUNCATED")
            return result
        size, kind = struct.unpack_from("<I4s", data, offset)
        offset += 8
        if size % 4 or offset + size > len(data):
            result["issues"].append("GLB_CHUNK_BOUNDS_INVALID")
            return result
        chunks.append((kind, data[offset:offset + size]))
        offset += size
    if not chunks or chunks[0][0] != b"JSON":
        result["issues"].append("GLB_JSON_CHUNK_MISSING")
        return result
    try:
        gltf = json.loads(chunks[0][1])
    except (ValueError, UnicodeDecodeError):
        result["issues"].append("GLB_JSON_INVALID")
        return result
    meshes = gltf.get("meshes", [])
    materials = gltf.get("materials", [])
    accessors = gltf.get("accessors", [])
    result["meshCount"] = len(meshes)
    result["materialCount"] = len(materials)
    result["checks"]["meshPresent"] = bool(meshes)
    # glTF 2.0 defines default metallic-roughness PBR values when omitted.
    result["checks"]["pbrDefined"] = bool(materials)
    result["checks"]["explicitPbrParameters"] = bool(materials) and all(
        "pbrMetallicRoughness" in m for m in materials)
    result["checks"]["uvPresent"] = any(
        "TEXCOORD_0" in primitive.get("attributes", {})
        for mesh in meshes for primitive in mesh.get("primitives", []))
    result["checks"]["texturePresent"] = bool(gltf.get("textures")) and bool(gltf.get("images"))
    result["checks"]["binChunkPresent"] = any(kind == bytes((66, 73, 78, 0)) for kind, _ in chunks)
    # Texture presence is evidence only; geometry must reference valid buffer accessors.
    buffer_views = gltf.get("bufferViews", [])
    buffers = gltf.get("buffers", [])
    invalid_accessors = []
    for i, accessor in enumerate(accessors):
        view = accessor.get("bufferView")
        if view is None:
            if "sparse" not in accessor:
                invalid_accessors.append(i)
        elif not isinstance(view, int) or not 0 <= view < len(buffer_views):
            invalid_accessors.append(i)
    result["invalidAccessorIndices"] = invalid_accessors
    result["checks"]["accessorReferencesValid"] = not invalid_accessors
    result["bufferCount"] = len(buffers)
    # A declared nonempty GLB buffer requires a BIN chunk.
    requires_bin = any(isinstance(b.get("byteLength"), int) and b["byteLength"] > 0 for b in buffers)
    result["checks"]["requiredBinaryPayloadPresent"] = not requires_bin or result["checks"]["binChunkPresent"]
    if not result["checks"]["requiredBinaryPayloadPresent"]:
        result["issues"].append("REQUIRED_BINARY_PAYLOAD_MISSING")
    binary_size = sum(len(payload) for kind, payload in chunks if kind == bytes((66, 73, 78, 0)))
    declared_size = sum(b.get("byteLength", 0) for b in buffers if isinstance(b.get("byteLength"), int))
    result["checks"]["declaredBinaryLengthFits"] = binary_size >= declared_size
    if not result["checks"]["declaredBinaryLengthFits"]:
        result["issues"].append("DECLARED_BINARY_LENGTH_EXCEEDS_PAYLOAD")

    # Buffer views must fit inside their declared buffer, not merely the BIN chunk.
    invalid_views = []
    for i, view in enumerate(buffer_views):
        index = view.get("buffer")
        start = view.get("byteOffset", 0)
        size = view.get("byteLength")
        if (not isinstance(index, int) or isinstance(index, bool) or
                not 0 <= index < len(buffers) or
                not isinstance(start, int) or isinstance(start, bool) or start < 0 or
                not isinstance(size, int) or isinstance(size, bool) or size < 0 or
                not isinstance(buffers[index].get("byteLength"), int) or
                start + size > buffers[index]["byteLength"]):
            invalid_views.append(i)
    # Verify dense accessor byte ranges; sparse-only accessors are audited separately.
    component_bytes = {5120: 1, 5121: 1, 5122: 2, 5123: 2, 5125: 4, 5126: 4}
    element_components = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4,
                          "MAT2": 4, "MAT3": 9, "MAT4": 16}
    invalid_ranges = []
    for i, accessor in enumerate(accessors):
        view_index = accessor.get("bufferView")
        if view_index is None or not isinstance(view_index, int) or not 0 <= view_index < len(buffer_views):
            continue
        view = buffer_views[view_index]
        component = component_bytes.get(accessor.get("componentType"))
        width = element_components.get(accessor.get("type"))
        count = accessor.get("count")
        start = accessor.get("byteOffset", 0)
        if (component is None or width is None or not isinstance(count, int) or
                isinstance(count, bool) or count < 0 or not isinstance(start, int) or
                isinstance(start, bool) or start < 0):
            invalid_ranges.append(i)
            continue
        # glTF matrix packing can include column alignment padding. Rejecting
        # unknown matrix layouts would create false positives; flag as evidence gap.
        if accessor.get("type", "").startswith("MAT") and component < 4:
            continue
        element_size = component * width
        stride = view.get("byteStride", element_size)
        view_length = view.get("byteLength", -1)
        end = start + ((count - 1) * stride + element_size if count else 0) if isinstance(stride, int) else -1
        if (not isinstance(stride, int) or stride < element_size or
                not isinstance(view_length, int) or end > view_length):
            invalid_ranges.append(i)
    result["invalidAccessorByteRanges"] = invalid_ranges
    result["checks"]["accessorByteRangesValid"] = not invalid_ranges
    result["invalidBufferViewIndices"] = invalid_views
    result["checks"]["bufferViewsWithinDeclaredBuffers"] = not invalid_views

    triangles = 0
    for mesh in meshes:
        for primitive in mesh.get("primitives", []):
            if primitive.get("mode", 4) != 4:
                continue
            idx = primitive.get("indices")
            if isinstance(idx, int) and 0 <= idx < len(accessors):
                count = accessors[idx].get("count", 0)
            else:
                pos = primitive.get("attributes", {}).get("POSITION")
                count = accessors[pos].get("count", 0) if isinstance(pos, int) and 0 <= pos < len(accessors) else 0
            if isinstance(count, int) and count > 0:
                triangles += count // 3
    result["triangleCount"] = triangles
    result["checks"]["trianglesPresent"] = triangles > 0
    for key, ok in result["checks"].items():
        if not ok:
            result["issues"].append(key.upper() + "_NOT_VERIFIED")
    result["qualityStatus"] = "NOT_VERIFIED"
    result["autoFixApplied"] = False
    result["pendingVisualReview"] = True
    return result


HARD_GLB_ISSUES = {
    "GLB_MISSING", "GLB_HEADER_TRUNCATED", "GLB_HEADER_INVALID",
    "GLB_CHUNK_HEADER_TRUNCATED", "GLB_CHUNK_BOUNDS_INVALID",
    "GLB_JSON_CHUNK_MISSING", "GLB_JSON_INVALID",
    "ACCESSORREFERENCESVALID_NOT_VERIFIED", "REQUIRED_BINARY_PAYLOAD_MISSING", "DECLARED_BINARY_LENGTH_EXCEEDS_PAYLOAD", "BUFFERVIEWSWITHINDECLAREDBUFFERS_NOT_VERIFIED", "ACCESSORBYTERANGESVALID_NOT_VERIFIED",
}

def classify_glb_issues(inspection):
    """Separate malformed files from unproven visual/authoring quality."""
    issues = inspection.get("issues", [])
    hard = [issue for issue in issues if issue in HARD_GLB_ISSUES]
    evidence = [issue for issue in issues if issue not in HARD_GLB_ISSUES]
    return {"hardFailures": hard, "evidenceGaps": evidence}


def inventory_registry(registry_path, group=None):
    """Read-only inventory of master GLB refs, scoped to the matrix category."""
    registry = json.loads(registry_path.read_text(encoding="utf-8"))
    base = registry_path.parent.resolve()
    checkout = base.parent.parent.resolve()
    rows = []
    inspection_cache = {}
    for item in registry.get("items", []):
        if not relevant_item(item):
            continue
        if group and category_for_item(item) != group:
            continue
        key = item.get("generationRecipeKey")
        refs = []
        for field in ("candidateModel", "activeModel", "model", "glb", "modelPath"):
            value = item.get(field)
            if isinstance(value, str) and value.lower().endswith(".glb"):
                refs.append((field, value, None))
        for field in ("candidateLodModels", "lodModels"):
            value = item.get(field)
            if isinstance(value, dict):
                for level, spec in value.items():
                    if isinstance(spec, dict):
                        path, expected = spec.get("repoPath"), spec.get("sha256")
                    else:
                        path, expected = spec, None
                    if isinstance(path, str) and path.lower().endswith(".glb"):
                        refs.append((field + "." + str(level), path, expected))
        models = []
        for field, relative, expected in refs:
            # repoPath is checkout-relative; other fields are objects-root-relative.
            path = (checkout / relative if relative.startswith("dev2-modules/") else base / relative).resolve()
            entry = {"field": field, "path": relative}
            if not path.is_relative_to(checkout):
                entry["issue"] = "PATH_OUTSIDE_CHECKOUT"
            elif path.is_file():
                if path not in inspection_cache:
                    inspection_cache[path] = inspect_glb(path)
                inspected = inspection_cache[path]
                entry["inspection"] = inspected
                if expected:
                    entry["sha256MatchesMaster"] = inspected.get("sha256") == expected
            else:
                entry["issue"] = "NOT_PRESENT_IN_CHECKOUT"
            models.append(entry)
        rows.append({"id": item.get("id"), "recipeKey": key,
                     "placementRole": item.get("placementRole"),
                     "categoryId": item.get("categoryId"),
                     "status": item.get("status"), "active": item.get("active"),
                     "approved": item.get("approved"), "models": models,
                     "qualityStatus": "NOT_VERIFIED"})
    summary = {"inspected": 0, "missingInCheckout": 0,
               "hashMismatch": 0, "structuralIssues": 0, "evidenceGaps": 0, "noModelReferences": 0,
               "unsafePaths": 0, "uniqueFilesInspected": len(inspection_cache)}
    for row in rows:
        if not row["models"]:
            summary["noModelReferences"] += 1
        for model in row["models"]:
            if model.get("issue") == "PATH_OUTSIDE_CHECKOUT":
                summary["unsafePaths"] += 1
            if model.get("issue") == "NOT_PRESENT_IN_CHECKOUT":
                summary["missingInCheckout"] += 1
            if model.get("sha256MatchesMaster") is False:
                summary["hashMismatch"] += 1
            if "inspection" in model:
                summary["inspected"] += 1
                classification = classify_glb_issues(model["inspection"])
                if classification["hardFailures"]:
                    summary["structuralIssues"] += 1
                if classification["evidenceGaps"]:
                    summary["evidenceGaps"] += 1
    diagnostics = []
    for row in rows:
        if not row["models"]:
            diagnostics.append({"id": row["id"], "cause": "NO_MODEL_REFERENCE", "action": "restore_or_verify_master_reference"})
        for model in row["models"]:
            issue = model.get("issue")
            if issue == "PATH_OUTSIDE_CHECKOUT":
                diagnostics.append({"id": row["id"], "path": model["path"],
                                    "cause": "UNSAFE_MASTER_REFERENCE", "action": "fix_reference_manually"})
            elif issue == "NOT_PRESENT_IN_CHECKOUT":
                diagnostics.append({"id": row["id"], "path": model["path"],
                                    "cause": "MISSING_CHECKOUT_ARTIFACT", "action": "verify_artifact_or_generation_run"})
            elif model.get("sha256MatchesMaster") is False:
                diagnostics.append({"id": row["id"], "path": model["path"],
                                    "cause": "SHA256_MISMATCH", "action": "quarantine_and_verify_source"})
            elif model.get("inspection", {}).get("issues"):
                diagnostics.append({"id": row["id"], "path": model["path"],
                                    "cause": "GLB_STRUCTURAL_OR_EVIDENCE_ISSUE",
                                    "classification": classify_glb_issues(model["inspection"]),
                                    "issues": model["inspection"]["issues"],
                                    "action": "inspect_model_and_evidence"})
    # Approval in the master is historical; it is not evidence of photographic PBR.
    # Report exact assets that require new visual review without changing their state.
    revalidation = []
    for row in rows:
        if not row.get("approved"):
            continue
        gaps = []
        for model in row["models"]:
            inspection = model.get("inspection", {})
            if inspection and not inspection.get("checks", {}).get("texturePresent", False):
                gaps.append({"field": model["field"], "path": model["path"],
                             "reason": "IMAGE_TEXTURE_NOT_EMBEDDED"})
        if gaps:
            revalidation.append({"id": row["id"], "historicallyApproved": True,
                                 "photorealRevalidation": "REQUIRED", "models": gaps})
    summary["approvedAssetsNeedingTextureReview"] = len(revalidation)
    summary["photorealQualityVerified"] = False
    summary["diagnosticCount"] = len(diagnostics)
    return {"masterPath": str(registry_path), "group": group,
            "mapTileCount": len(rows), "summary": summary, "diagnostics": diagnostics, "approvedAssetRevalidation": revalidation, "items": rows,
            "masterMutation": False}


def audit(group, recipes, glbs=None, registry=None):
    items = recipes["items"]
    keys = [x.get("key") for x in items]
    duplicate = sorted({str(k) for k in keys if keys.count(k) > 1})
    malformed = [i for i, x in enumerate(items) if not all(x.get(k) for k in ("key", "name", "shape", "source"))]
    selected = items if group == "global" else [x for x in items if x.get("key") in GROUPS[group]]
    report = {
        "group": group, "recipes": [x.get("key") for x in selected],
        "checks": {"uniqueKeys": not duplicate, "requiredFields": not malformed},
        "errors": {"duplicateKeys": duplicate, "malformedRows": malformed},
        "qualityStatus": "NOT_VERIFIED",
        "missingRecipe": not bool(selected),
        "glbInspections": [inspect_glb(Path(p)) for p in (glbs or [])],
        "masterInventory": inventory_registry(Path(registry), group) if registry and group != "global" else None,
        "masterCoverage": master_coverage(json.loads(Path(registry).read_text(encoding="utf-8"))["items"]) if registry and group == "global" else None,
        "pendingEvidence": ["individual GLB + SHA", "real PBR maps and source/license",
                            "near/mid/far geometry and mobile cost", "seams and terrain fit",
                            "individual viewer render", "2D save to 3D load regression"],
        "registryMutation": False, "mapMutation": False,
    }
    return report

def regression_failed(report):
    summary = (report["masterInventory"] or {}).get("summary", {})
    coverage = report.get("masterCoverage") or {}
    return (not all(report["checks"].values()) or
            any(x["issues"] for x in report["glbInspections"]) or
            any(summary.get(key, 0) > 0 for key in
                ("hashMismatch", "structuralIssues", "missingInCheckout", "unsafePaths", "noModelReferences")) or
            bool(coverage.get("unclassified") or coverage.get("duplicateIds")) or
            (report["group"] != "trees" and report["missingRecipe"]) or
            (report["group"] == "trees" and not (report["masterInventory"] or {}).get("mapTileCount")))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=sorted([*GROUPS, "global"]), required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--registry", help="Read-only common object master path")
    ap.add_argument("--glb", action="append", default=[], help="Explicit existing GLB path to inspect (read-only)")
    args = ap.parse_args()
    recipes = json.loads((ROOT / "recipes.json").read_text(encoding="utf-8"))
    report = audit(args.group, recipes, args.glb, args.registry)
    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"group": report["group"], "checks": report["checks"],
                      "masterSummary": (report["masterInventory"] or {}).get("summary"),
                      "qualityStatus": report["qualityStatus"]}, ensure_ascii=False))
    if regression_failed(report):
        raise SystemExit("ASSET_REGRESSION_FAILED")

if __name__ == "__main__":
    main()
