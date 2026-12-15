"""Register validated exported runtime GLBs without overwriting collision definitions."""
import argparse,hashlib,json
from pathlib import Path
from register_models import inspect

def register(master,folder,relative):
    data=json.loads(master.read_text());report=json.loads((folder/"runtime-master-export.json").read_text());size=report["cellSize"]
    rows={e["id"]:e for e in data["runtime_definitions"]}
    exports=report["models"]
    assert len(exports)==len(rows)==63 and {x["id"] for x in exports}==set(rows)
    for e in exports:
        assert e["status"]=="review_only"
        p=folder/e["url"];m=inspect(p);assert m["triangles"]>0 and p.stat().st_size==e["bytes"]
        variant={"url":relative+"/"+e["url"],"cellSize":size,"season":"summer","bounds":e["bounds"],"sha256":hashlib.sha256(p.read_bytes()).hexdigest(),**m,"adoption":"collision_and_visual_parity_pending"}
        rows[e["id"]].setdefault("glb_variants",{})[str(size)]=variant
        rows[e["id"]]["backend"]="procedural_with_registered_glb_candidate"
    data["summary"]["runtime_glb_candidates"]=sum(bool(e.get("glb_variants")) for e in rows.values())
    data["summary"]["runtime_glb_variant_count"]=sum(len(e.get("glb_variants",{})) for e in rows.values())
    data["summary"]["runtime_glb_adopted"]=0
    master.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    print("RUNTIME MASTER",size,len(exports),data["summary"]["runtime_glb_variant_count"])
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("master",type=Path);p.add_argument("folder",type=Path);p.add_argument("relative");a=p.parse_args();register(a.master,a.folder,a.relative)
