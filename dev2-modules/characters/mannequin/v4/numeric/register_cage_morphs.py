"""Register independently generated cage/globe morphs for numeric GLB fitting.

A normalized [-1,1] setting selects the endpoint on either side of the
preset baseline. This never edits geometry or silently accepts absent targets.
"""
import argparse
import json
from pathlib import Path
from audit_anatomy_glb_v4 import glb
from numeric_core import pack

def convert(source, schema_path, output):
    source, schema_path, output = map(Path, (source, schema_path, output))
    if source.resolve() == output.resolve():
        raise ValueError("Original GLB must be preserved")
    doc, binary = glb(source)
    specs = json.loads(schema_path.read_text())
    if not isinstance(specs, dict) or not specs:
        raise ValueError("Missing cage morph specifications")
    existing_schema = doc.get("extras", {}).get("v4_numeric_schema", {})
    controls = dict(existing_schema.get("controls", {}))
    meshes = {node["name"]: doc["meshes"][node["mesh"]]
              for node in doc["nodes"] if "mesh" in node and "name" in node}
    for name, spec in specs.items():
        if name in controls:
            raise ValueError("Duplicate numeric control " + name)
        targets = spec["targets"]
        if targets != [name + "__MIN", name + "__MAX"]:
            raise ValueError("Incorrect endpoint naming " + name)
        nodes = spec.get("nodes", [spec["node"]] if "node" in spec else [])
        if len(targets) != 2 or len(set(targets)) != 2 or not nodes or len(set(nodes)) != len(nodes):
            raise ValueError("Invalid cage binding " + name)
        for node in nodes:
            if node not in meshes:
                raise ValueError("Missing cage node " + name + ":" + node)
            mesh = meshes[node]
            names = mesh.get("extras", {}).get("targetNames", [])
            if len(mesh["primitives"]) != 1:
                raise ValueError("Unsupported cage mesh " + node)
            for target in targets:
                if names.count(target) != 1:
                    raise ValueError("Missing cage target " + node + ":" + target)
                prim = mesh["primitives"][0]
                index = names.index(target)
                if index >= len(prim.get("targets", [])) or "POSITION" not in prim["targets"][index]:
                    raise ValueError("Missing POSITION " + target)
                pos = doc["accessors"][prim["attributes"]["POSITION"]]
                morph = doc["accessors"][prim["targets"][index]["POSITION"]]
                if morph["count"] != pos["count"] or morph["type"] != "VEC3":
                    raise ValueError("Cage topology mismatch " + target)
        import math
        bounds = (spec["min"], spec["baseline"], spec["max"])
        if any(not isinstance(x, (int, float)) or not math.isfinite(x) for x in bounds):
            raise ValueError("Nonfinite physical range " + name)
        if not (bounds[0] <= bounds[1] <= bounds[2]) or bounds[0] == bounds[2]:
            raise ValueError("Invalid physical range " + name)
        group = ("目" if name.startswith(("cage_eye_", "globe_")) else
                 "鼻" if name.startswith("cage_nose_") else
                 "口" if name.startswith("cage_mouth_") else "輪郭")
        controls[name] = {"type": "morph", "min": -1, "max": 1,
                          "default": 0, "nodes": nodes,
                          "targets": targets, "group": group,
                          "physical_min": spec["min"],
                          "physical_max": spec["max"],
                          "physical_baseline": spec["baseline"]}
    doc.setdefault("extras", {})["v4_numeric_schema"] = {**existing_schema, "controls": controls}
    pack(doc, bytearray(binary), output)
    return len(specs)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("source", "schema", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    print(convert(args.source, args.schema, args.output))
