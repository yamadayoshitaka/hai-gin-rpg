"""Candidate geometry handlers for the registration runner."""
import json
from pathlib import Path
import image_analysis,measurement,structure,material_resolution
from checkpoint import save
def handlers(repo):
    repo=Path(repo).resolve()
    def read(root,deps,stage):
        records=[x for x in deps[stage] if x["path"].endswith("/"+stage+".json")]
        if len(records)!=1:raise ValueError("missing stage JSON "+stage)
        return json.loads((root/records[0]["path"]).read_text())
    def write(root,stage,data):
        rel=stage+"/"+stage+".json"
        save(root/rel,data)
        return [rel]
    def analyze(root,inputs,deps):
        output=root/"image_analysis"/"raw"
        data=image_analysis.run(inputs["request"],inputs["regions"],output,repo=repo)
        if data is None:data=json.loads((output/"measurements.json").read_text())
        paths=write(root,"image_analysis",data)
        return paths+[p.relative_to(root).as_posix() for p in sorted(output.rglob("*")) if p.is_file()]
    def measure(root,inputs,deps):
        return write(root,"measurement",measurement.run(read(root,deps,"image_analysis"),inputs["measurementSpec"]))
    def build(root,inputs,deps):
        return write(root,"structure",structure.run(read(root,deps,"measurement"),inputs["structureSpec"]))
    def materials(root,inputs,deps):
        return write(root,"materials",material_resolution.run(read(root,deps,"structure"),inputs["materialMaster"]))
    return {"image_analysis":analyze,"measurement":measure,"structure":build,"materials":materials}
