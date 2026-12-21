import json, hashlib, sys
from pathlib import Path
from graphlib import TopologicalSorter
from jsonschema import Draft202012Validator
from PIL import Image
root = Path(__file__).resolve().parent.parent
reg = root / "registration"
request = json.loads(Path(sys.argv[1]).read_text())
schema = json.loads((reg / "request.schema.json").read_text())
errors = [f"{e.json_path}: {e.message}" for e in Draft202012Validator(schema).iter_errors(request)]
stages = json.loads((reg / "stages.json").read_text())["stages"]
ids = {s["id"] for s in stages}
if len(ids) != len(stages):
    errors.append("Duplicate stage IDs")
graph = {s["id"]: s["dependsOn"] for s in stages}
if any(d not in ids for deps in graph.values() for d in deps):
    errors.append("Unknown stage dependency")
try:
    order = list(TopologicalSorter(graph).static_order())
except ValueError as e:
    errors.append(str(e))
    order = []
for item in request.get("inputs", []):
    p = (root / item["path"]).resolve()
    if not p.is_relative_to(root) or not p.is_file():
        errors.append(f"Invalid input: {item['path']}")
        continue
    digest = hashlib.sha256(p.read_bytes()).hexdigest()
    if digest != item.get("sha256"):
        errors.append(f"SHA256 mismatch: {item['path']}; actual={digest}")
    if item.get("role") == "reference":
        try:
            with Image.open(p) as im:
                w,h = im.size
                im.verify()
            meta = item.get("image", {})
            if (w,h) != (meta.get("widthPx"),meta.get("heightPx")):
                errors.append(f"Image dimensions mismatch: {item['path']}; actual={w}x{h}")
        except Exception as e:
            errors.append(f"Invalid image: {e}")
for m in request.get("missingInformation", []):
    if m.get("severity") == "blocking":
        errors.append(f"Unresolved: {m['field']}: {m['reason']}")
print(json.dumps({"ok":not errors,"errors":errors,"stageOrder":order},ensure_ascii=False,indent=2))
sys.exit(1 if errors else 0)
