"""Stage adapters; explicit physical specifications remain required."""
import json,subprocess,tempfile
from pathlib import Path
from checkpoint import save
import part_physics,assembly_physics,collision,durability,destruction,weathering,lod
def handlers(repo):
    repo=Path(repo).resolve()
    def read(root,deps,stage):
        rows=[x for x in deps[stage] if x["path"].endswith("/"+stage+".json")]
        if len(rows)!=1:raise ValueError("missing stage "+stage)
        return json.loads((root/rows[0]["path"]).read_text())
    def model(root,inputs,deps):
        with tempfile.TemporaryDirectory(dir=root,prefix="blender-") as tmp:
            out=Path(tmp)
            subprocess.run(["blender","-b","--python-exit-code","1","--python",str(Path(__file__).with_name("model.py")),"--",str(root/"structure/structure.json"),str(root/"materials/materials.json"),str(out)],check=True)
            dest=root/"model";dest.mkdir(exist_ok=True)
            for name in ("candidate.glb","model.json"):(out/name).replace(dest/name)
        return ["model/candidate.glb","model/model.json"]
    def physics(root,inputs,deps):
        s=json.loads((root/"structure/structure.json").read_text())
        m=read(root,deps,"materials")
        p=part_physics.run(s,m); a=assembly_physics.run(s,p)
        c=collision.run(s,inputs["collisionSpec"])
        d=durability.run(s,m,c,inputs["durabilitySpec"])
        results={"parts":p,"assembly":a,"collision":c,"durability":d,
          "destruction":destruction.run(d,inputs["supports"]),
          "weathering":weathering.run(m,c,inputs["weatheringSpec"],None,0)}
        paths=[]
        for name,data in results.items():
            rel="physics/"+name+".json";save(root/rel,data);paths.append(rel)
        rel="physics/physics.json";save(root/rel,{"status":"candidate","objectId":s["objectId"],"strengthReady":d["strengthReady"],"artifacts":paths,"review_required":True});return paths+[rel]
    def lod_stage(root,inputs,deps):
        s=json.loads((root/"structure/structure.json").read_text())
        c=collision.run(s,inputs["collisionSpec"])
        data=lod.run(s,c,inputs["triangleCounts"],inputs["lodSpec"])
        rel="lod/lod.json";save(root/rel,data);return [rel]
    return {"model":model,"physics":physics,"lod":lod_stage}
