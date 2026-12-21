"""Resolve shared materials by ID without writing to the master."""
import argparse,json,math,hashlib
from pathlib import Path
REPO=Path(__file__).resolve().parents[3]
def run(structure,master):
    if structure.get("status")!="candidate": raise ValueError("candidate required")
    items={}
    categories={c["id"] for c in master["categories"]}
    for m in master["items"]:
        mid=m["id"]
        if mid in items: raise ValueError("duplicate material ID")
        items[mid]=m
    resolved={}; bindings=[]; warnings=[]
    for part in structure["parts"]:
        mid=part["materialId"]
        if mid not in items: raise ValueError("unknown material: "+mid)
        m=items[mid]
        if m["categoryId"] not in categories: raise ValueError("unknown category")
        p=m["pbr"]; color=p["baseColor"]
        values=[*color,p["metallic"],p["roughness"]]
        if len(color)!=4 or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=1 for v in values):
            raise ValueError("invalid PBR values: "+mid)
        density=m["physical"]["density"]
        if type(density) not in (int,float) or not math.isfinite(density) or density<=0:
            raise ValueError("invalid density: "+mid)
        if mid not in resolved:
            resolved[mid]=m
            if m.get("status")!="approved": warnings.append("Unapproved material: "+mid)
            if m["physical"].get("valuesStatus")!="verified": warnings.append("Unverified physical values: "+mid)
            if m.get("textures",{}).get("status")!="verified": warnings.append("Texture review required: "+mid)
        bindings.append({"partId":part["id"],"materialId":mid,
                         "grainAxis":part.get("machining",{}).get("grainAxis",m.get("mapping",{}).get("grainAxis"))})
    return {"status":"candidate","objectId":structure["objectId"],"masterVersion":master["version"],
            "materials":list(resolved.values()),"bindings":bindings,"warnings":warnings,
            "review_required":True}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    for name in ("structure","master","output"): p.add_argument(name,type=Path)
    a=p.parse_args(); out=a.output.resolve()
    if (REPO/"work/registration").resolve() not in out.parents: raise ValueError("candidate work directory required")
    raw=a.master.read_bytes()
    result=run(json.loads(a.structure.read_text()),json.loads(raw))
    result["masterSha256"]=hashlib.sha256(raw).hexdigest()
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open("x",encoding="utf-8") as f: json.dump(result,f,indent=2,allow_nan=False)
