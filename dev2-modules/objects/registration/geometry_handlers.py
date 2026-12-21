"""Candidate geometry handlers for the registration runner."""
import json
from pathlib import Path
import image_analysis,measurement,structure,material_resolution,semantic_merge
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
        measured=read(root,deps,"measurement")
        spec=inputs["structureSpec"]
        if "semanticRecognition" not in inputs:
            return write(root,"structure",structure.run(measured,spec))
        merged=semantic_merge.run(inputs["semanticRecognition"],measured,inputs.get("semanticTolerance",0.05))
        save(root/"structure"/"semantic-merge.json",merged)
        if not merged["structureReady"]:
            raise ValueError("semantic merge blocked; see structure/semantic-merge.json")
        spec={"rootAssemblyId":spec["rootAssemblyId"],"parts":merged["parts"],"assemblies":merged["assemblies"]}
        result=structure.run(measured,spec)
        provenance={(a["id"],c["instanceId"]):c["provenance"] for a in merged["assemblies"] for c in a["children"]}
        for a in result["assemblies"]:
            for c in a["children"]:
                c["transformProvenance"]=provenance[(a["id"],c["instanceId"])]
        return write(root,"structure",result)+["structure/semantic-merge.json"]
    def materials(root,inputs,deps):
        return write(root,"materials",material_resolution.run(read(root,deps,"structure"),inputs["materialMaster"]))
    return {"image_analysis":analyze,"measurement":measure,"structure":build,"materials":materials}
