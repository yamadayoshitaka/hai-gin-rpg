"""Fail-closed audit of numeric control independence on a real GLB.

Reports overlap and unintentional changes to unrelated mesh nodes. Overlap is
diagnostic, not automatic failure: eyelid/lash and anatomical boundary sharing
may be intentional. Requires numpy and existing V4 GLB reader.
"""
import argparse
import json
import sys
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_anatomy_glb_v4 import glb, read


def audit(path, epsilon=1e-8):
    if not np.isfinite(epsilon) or epsilon < 0:
        raise ValueError("epsilon must be finite and nonnegative")
    doc, binary = glb(Path(path))
    controls = doc["extras"]["v4_numeric_schema"]["controls"]
    nodes = {n["name"]: doc["meshes"][n["mesh"]] for n in doc["nodes"]
             if "mesh" in n and "name" in n}
    supports = {}
    errors = []
    for key, spec in controls.items():
        if spec.get("type") != "morph":
            continue
        bound = spec.get("nodes", [])
        if (not bound or len(set(bound)) != len(bound)
                or len(spec.get("targets", [])) != 2
                or len(set(spec["targets"])) != 2):
            errors.append(f"{key}: invalid node binding")
            continue
        supports[key] = {}
        for node in bound:
            if node not in nodes:
                errors.append(f"{key}: missing node {node}")
                continue
            mesh = nodes[node]
            if len(mesh["primitives"]) != 1:
                errors.append(f"{key}: unsupported primitive count {node}")
                continue
            prim = mesh["primitives"][0]
            names = mesh.get("extras", {}).get("targetNames", [])
            mask = None
            for target in spec.get("targets", []):
                if names.count(target) != 1 or names.index(target) >= len(prim.get("targets", [])):
                    errors.append(f"{key}: missing/duplicate target {node}:{target}")
                    continue
                accessor = prim["targets"][names.index(target)].get("POSITION")
                if accessor is None:
                    errors.append(f"{key}: missing POSITION {node}:{target}")
                    continue
                delta = read(doc, binary, accessor)
                if delta.ndim != 2 or delta.shape[1] != 3 or not np.isfinite(delta).all():
                    errors.append(f"{key}: invalid delta {node}:{target}")
                    continue
                changed = np.any(np.abs(delta) > epsilon, axis=1)
                mask = changed if mask is None else mask | changed
            if mask is not None:
                supports[key][node] = set(np.flatnonzero(mask).tolist())
                if not supports[key][node]:
                    errors.append(f"{key}: zero-effect control {node}")
    per_control = {key: {node: len(vertices) for node, vertices in sorted(node_map.items())}\n                   for key, node_map in sorted(supports.items())}\n    overlaps = []
    keys = sorted(supports)
    for i, left in enumerate(keys):
        for right in keys[i + 1:]:
            common = set(supports[left]) & set(supports[right])
            for node in sorted(common):
                shared = len(supports[left][node] & supports[right][node])
                if shared:
                    overlaps.append({"controls": [left, right], "node": node,
                                     "shared_vertices": shared})
    return {"glb": str(path), "morph_controls": len(keys),
            "errors": errors, "overlap_pairs": len(overlaps),
            "overlaps": overlaps, "per_control_changed_vertices": per_control,\n            "pass_structural": not errors,
            "independence_approved": False,
            "note": "Overlap requires semantic review; no automatic independence approval."}


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("glb", type=Path)
    p.add_argument("--output", type=Path)
    p.add_argument("--epsilon", type=float, default=1e-8)
    args = p.parse_args()
    result = audit(args.glb, args.epsilon)
    payload = json.dumps(result, ensure_ascii=False, indent=2)
    if args.output:
        args.output.write_text(payload, encoding="utf-8")
    else:
        print(payload)
    raise SystemExit(0 if result["pass_structural"] else 1)
