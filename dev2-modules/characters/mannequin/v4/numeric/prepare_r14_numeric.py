"""Register R14 cage/globe controls in a generated GLB, then verify every binding.

Offline only; no Actions, no master overwrite, no automatic quality approval.
Usage: python prepare_r14_numeric.py GENERATED.glb cage_morph_schema.json OUTPUT.glb REPORT.json
"""
import argparse
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from register_cage_morphs import convert
from audit_anatomy_glb_v4 import glb, read
import numpy as np

def sha(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def run(source, schema, output, report):
    source, schema, output, report = map(Path, (source, schema, output, report))
    if len({p.resolve() for p in (source, output, report)}) != 3:
        raise ValueError("Source, output and report paths must differ")
    source_hash = sha(source)
    with TemporaryDirectory(prefix='r14_numeric_') as tmp:
        candidate = Path(tmp) / 'registered.glb'
        count = convert(source, schema, candidate)
        doc, buffer = glb(candidate)
        controls = doc["extras"]["v4_numeric_schema"]["controls"]
        specs = json.loads(schema.read_text())
        validated = 0
        for name, spec in specs.items():
            binding = controls[name]
            for node_name in binding["nodes"]:
                node = next(n for n in doc["nodes"] if n.get("name") == node_name and "mesh" in n)
                mesh = doc["meshes"][node["mesh"]]
                prim = mesh["primitives"][0]
                names = mesh["extras"]["targetNames"]
                for target in binding["targets"]:
                    index = names.index(target)
                    delta = read(doc, buffer, prim["targets"][index]["POSITION"])
                    if not np.isfinite(delta).all():
                        raise ValueError("Nonfinite real GLB morph " + node_name + ":" + target)
                    validated += 1
        del buffer, doc
        if sha(source) != source_hash:
            raise ValueError("Source GLB changed during registration")
        registered_hash = sha(candidate)
        candidate.replace(output)
    evidence = {"source_sha256": source_hash, "registered_sha256": registered_hash,
                "registered_controls": count, "validated_mesh_target_pairs": validated,
                "quality_approved": False, "image_fit_verified": False,
                "eyelash_contact_verified": False}
    report.write_text(json.dumps(evidence, ensure_ascii=False, indent=2))
    return evidence

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for key in ("source", "schema", "output", "report"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.source, args.schema, args.output, args.report), indent=2))
