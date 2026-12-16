"""python tools/prepare_hair_edits.py report.json edits.json
Review candidate names before editing; neutral defaults do not alter geometry.
"""
import argparse
import json
from pathlib import Path

p = argparse.ArgumentParser()
p.add_argument("report", type=Path)
p.add_argument("output", type=Path)
p.add_argument("--mesh", action="append", required=True, help="Verified exact hair mesh name; repeat as needed")
a = p.parse_args()
report = json.loads(a.report.read_text(encoding="utf-8"))
candidates = {m["name"] for m in report["meshes"] if m["hair_candidate"]}
unknown = set(a.mesh) - candidates
if unknown:
    p.error("Not identified as hair candidates: " + ", ".join(sorted(unknown)))
edits = {name: {"offset":[0,0,0], "rotation_deg":[0,0,0], "scale":[1,1,1], "vertex_offsets":{}} for name in a.mesh}
a.output.parent.mkdir(parents=True, exist_ok=True)
with a.output.open("x", encoding="utf-8") as f:
    json.dump(edits, f, ensure_ascii=False, indent=2)
