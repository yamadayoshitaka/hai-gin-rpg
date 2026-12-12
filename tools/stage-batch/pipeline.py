import argparse,json,struct,subprocess,sys
from pathlib import Path
from inventory import inventory,ROOT
from prepare import prepare
HERE=Path(__file__).resolve().parent
def glb_json(path):
    with path.open("rb") as f:
        magic,version,size=struct.unpack("<4sII",f.read(12))
        if magic!=b"glTF" or version!=2 or size!=path.stat().st_size: raise ValueError("Invalid GLB header")
        length,kind=struct.unpack("<I4s",f.read(8))
        if kind!=b"JSON" or length>size-20: raise ValueError("Invalid GLB JSON chunk")
        return json.loads(f.read(length))
def main():
    p=argparse.ArgumentParser();p.add_argument("--target",default="all");p.add_argument("--blender",default="blender");p.add_argument("--output",type=Path,default=ROOT/"stage-output");a=p.parse_args()
    rows=[r for r in inventory() if a.target in ("all",r["id"])]
    if not rows: raise SystemExit("Unknown target")
    a.output.mkdir(parents=True,exist_ok=True)
    audit=[]; assets=[]
    for r in rows:
        id=r["id"]; dest=a.output/"assets/stage-models"/id; dest.mkdir(parents=True,exist_ok=True)
        try:
            prepare(r,ROOT/"assets/stage-source",a.output/"prepared")
            blend=ROOT/"assets/stage-source"/id/"model.blend"
            if not blend.is_file(): raise ValueError("Authored Blender model missing; reconstruction not implemented")
            contract=dest/"contract.json";contract.write_text(json.dumps({"required_clips":r["animation"],"interior":r["interior"]}))
            glb=dest/"model.glb"
            subprocess.run([a.blender,"--background","--python-exit-code","1","--python",str(HERE/"export_blender.py"),"--",str(blend),str(glb),str(contract)],check=True,timeout=600)
            doc=glb_json(glb); clips={x.get("name") for x in doc.get("animations",[])}
            if not set(r["animation"])<=clips: raise ValueError("Missing exported clips: "+str(set(r["animation"])-clips))
            if not doc.get("meshes"): raise ValueError("No exported meshes")
            assets.append({"id":id,"name":r["name"],"glb":f"assets/stage-models/{id}/model.glb","animations":sorted(clips),"quality":"structural_only"})
            audit.append({"id":id,"status":"exported_structural_only"})
        except Exception as e: audit.append({"id":id,"status":"blocked","error":str(e)})
    (a.output/"pipeline-audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    manifest=a.output/"assets/stage-models/manifest.json";manifest.parent.mkdir(parents=True,exist_ok=True);manifest.write_text(json.dumps({"assets":assets},ensure_ascii=False,indent=2))
    if any(x["status"]=="blocked" for x in audit): raise SystemExit(2)
if __name__=="__main__":main()
