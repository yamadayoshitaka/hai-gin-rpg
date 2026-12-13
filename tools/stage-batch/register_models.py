import argparse,json,struct
from pathlib import Path
def inspect(path):
    with path.open("rb") as f:
        magic,version,total=struct.unpack("<4sII",f.read(12))
        if magic!=b"glTF" or version!=2 or total!=path.stat().st_size:raise ValueError("Invalid GLB")
        length,kind=struct.unpack("<I4s",f.read(8))
        if kind!=b"JSON" or length>total-20:raise ValueError("Invalid JSON chunk")
        doc=json.loads(f.read(length))
    if not doc.get("meshes"):raise ValueError("No meshes")
    triangles=0
    for mesh in doc["meshes"]:
        for prim in mesh.get("primitives",[]):
            if prim.get("mode",4)==4:
                idx=prim.get("indices",prim.get("attributes",{}).get("POSITION"))
                if idx is not None:triangles+=doc["accessors"][idx]["count"]//3
    return {"triangles":triangles,"texture_count":len(doc.get("textures",[])),"normal_map_count":sum("normalTexture" in m for m in doc.get("materials",[])),"animations":[a.get("name",str(i)) for i,a in enumerate(doc.get("animations",[]))],"mesh_count":len(doc["meshes"]),"bytes":total}
def register(root):
    models=[];errors=[]
    for path in sorted(root.rglob("*.glb")):
        try:
            meta=inspect(path);rel=path.relative_to(root).as_posix()
            if path.stem.startswith(("state-","lod-")):continue
            variants={q.stem[6:]:q.relative_to(root).as_posix() for q in path.parent.glob("state-*.glb")} if path.stem=="material-review" else {}
            models.append({"id":rel,"name":path.stem,"url":rel,"status":"review_only","state_variants":variants,"lod_variants":{q.stem:q.relative_to(root).as_posix() for q in path.parent.glob("lod-*.glb")} if path.stem=="material-review" else {},**meta})
        except Exception as e:errors.append({"path":str(path),"error":str(e)})
    (root/"review-catalog.json").write_text(json.dumps({"models":models,"errors":errors},ensure_ascii=False,indent=2))
    return errors
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args();a.root.mkdir(parents=True,exist_ok=True)
    if register(a.root):raise SystemExit(2)
