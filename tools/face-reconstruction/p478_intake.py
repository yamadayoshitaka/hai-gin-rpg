"""Validate one-sheet or separate registered source views before any AI/Blender processing.
Never infer a missing view by mirroring, upscaling, or copying another view.
Bald head references must be rendered from the character checkpoint internally.
Hair masks must be estimated and reviewed internally; no external bald/hair cells required.
"""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image
import numpy as np
VIEWS=("front","left_45","left","left_rear_45","back","right_rear_45","right","right_45","top","bottom")
KINDS=("full",)
def validate(manifest,root,out):
    data=json.loads(manifest.read_text(encoding="utf-8"))
    report={"schema":"hair-intake-v2","character":data.get("character"),"required_views":list(VIEWS),"required_kinds":list(KINDS),"minimum_native_cell_px":512,"target_native_cell_px":4096,"errors":[],"cells":{},"accepted":False}
    errors=report["errors"]; seen={}; cache={}
    if data.get("schema")!="hair-intake-v2":errors.append("invalid schema")
    if not data.get("character"):errors.append("missing character")
    checkpoint=data.get("head_checkpoint",{})
    if not all(checkpoint.get(k) for k in ("run_id","artifact","blend","skin_object")):errors.append("matching head checkpoint not declared")
    report["head_checkpoint"]=checkpoint
    report["internal_reference_requirements"]={"bald":"render matching existing head at registered source camera angles","hair":"segment actual full view into hair/accessory/skin; reject failed masks before fusion"}
    entries=data.get("views",{})
    root=root.resolve()
    for view in VIEWS:
        for kind in KINDS:
            name=view+"/"+kind
            spec=entries.get(view,{}).get(kind)
            if not isinstance(spec,dict) or not spec.get("path"):
                errors.append(name+": missing source");continue
            try:
                path=(root/spec["path"]).resolve()
                if not path.is_relative_to(root):raise ValueError("path outside repository")
                if path not in cache:
                    with Image.open(path) as im:cache[path]=im.convert("RGB")
                im=cache[path]
                box=spec.get("box",[0,0,*im.size])
                if len(box)!=4 or any(type(v)!=int for v in box):raise ValueError("invalid integer crop")
                x0,y0,x1,y1=box
                if not (0<=x0<x1<=im.width and 0<=y0<y1<=im.height):raise ValueError("crop out of bounds")
                crop=im.crop(box);w,h=crop.size
                if spec.get("synthetic_view") or spec.get("mirrored") or spec.get("upscaled_only"):raise ValueError("synthetic substitute or upscaled-only source")
                native=spec.get("native_size",[w,h])
                if not isinstance(native,list) or len(native)!=2 or any(type(v)!=int or v<=0 for v in native):raise ValueError("invalid native dimensions")
                if min(w,h,*native)<512:raise ValueError("native cell below 512px")
                if native[0]>w or native[1]>h:raise ValueError("declared native dimensions exceed crop")
                arr=np.asarray(crop)
                if arr.std()<8:raise ValueError("blank source")
                # Identical inputs cannot count as another direction/type.
                thumb=np.asarray(crop.resize((64,64),Image.Resampling.LANCZOS))
                digest=hashlib.sha256(thumb.tobytes()).hexdigest()
                if digest in seen:raise ValueError("duplicate of "+seen[digest])
                seen[digest]=name
                report["cells"][name]={"path":spec["path"],"box":box,"actual_size":[w,h],"declared_native_size":native,"target_4k_met":min(native)>=4096,"source_sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
            except (OSError,ValueError,TypeError) as exc:errors.append(name+": "+str(exc))
    report["accepted"]=not errors
    report["limitations"]=["Only full views are input requirements; internal bald rendering and mask extraction must pass their own quality checks.","View labels and native-size declarations require human or upstream provenance verification; pixel dimensions do not certify native detail.","Intake success is not 3D geometry success. Diagonal camera calibration and true source-mask fit must pass separately."]
    out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
    return report["accepted"]
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--manifest",type=Path,required=True);p.add_argument("--root",type=Path,default=Path("."));p.add_argument("--out",type=Path,required=True);a=p.parse_args()
    if not a.manifest.is_file():
        a.out.parent.mkdir(parents=True,exist_ok=True);a.out.write_text(json.dumps({"accepted":False,"errors":["source manifest missing"]},indent=2))
        raise SystemExit("source manifest missing")
    raise SystemExit(0 if validate(a.manifest,a.root,a.out) else 1)
