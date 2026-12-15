"""Transfer prior independent hair mask calibration; never certify this inferred registration."""
import bpy,sys,json,os
from pathlib import Path
import numpy as np
if os.getenv("BLENDER_DEPS"): sys.path.insert(0,os.environ["BLENDER_DEPS"])
from PIL import Image
src,archive,out=map(Path,sys.argv[sys.argv.index("--")+1:][:3])
views=("front","back","left","right","top","bottom","front_left","front_right","back_left","back_right")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(src))
skin=bpy.data.objects.get("skin")
if not skin or skin.type!="MESH": raise ValueError("P535 skin mesh not found")
points=np.array([tuple(skin.matrix_world@v.co) for v in skin.data.vertices])
def find(name):
    paths=list(archive.rglob(name))
    if len(paths)!=1: raise ValueError(f"Expected exactly one {name}, got {paths}")
    return paths[0]
audit=json.loads((archive/"p584-output"/"audit.json").read_text())
cal=audit["stages"]["calibration"]
def mask(group,v):
    return Image.open(archive/"p580-originals"/"sam_masks"/(group+"_"+v+".png")).convert("L").point(lambda p:255 if p>127 else 0)
def bbox(im):
    q=im.getbbox()
    if q is None: raise ValueError("empty source mask")
    return np.array(q,dtype=float)
# Fit a uniform 3D similarity from independent bald silhouette extents, never hair.
ratios=[]; rows=[]; offsets=[]
for v,c in cal["bald"].items():
    p=np.asarray(c["projection"],float)
    a=p[:,:3]
    xy=points@a.T
    lo,hi=xy.min(0),xy.max(0)
    b=bbox(mask("bald",v))
    size=b[2:]-b[:2]
    ratios.extend((size/np.maximum(hi-lo,1e-9)).tolist())
    rows.extend(a.tolist())
    offsets.extend(((b[:2]+b[2:])/2-p[:,3]).tolist())
scale=float(np.median(ratios))
if not np.isfinite(scale) or scale<=0: raise ValueError("invalid inferred scale")
# Each projected midpoint must use its own axis-specific mesh extrema.
rhs=[]; errors={}
for v,c in cal["bald"].items():
    p=np.asarray(c["projection"],float); xy=points@p[:,:3].T
    b=bbox(mask("bald",v)); mid=(xy.min(0)+xy.max(0))/2
    rhs.extend(((b[:2]+b[2:])/2-p[:,3]-scale*mid).tolist())
t=np.linalg.lstsq(np.array(rows),np.array(rhs),rcond=None)[0]
for v,c in cal["bald"].items():
    p=np.asarray(c["projection"],float); xy=(points*scale+t)@p[:,:3].T+p[:,3]
    b=bbox(mask("bald",v))
    errors[v]={"bbox_residual_px":(np.r_[xy.min(0),xy.max(0)]-b).tolist()}
ref=out/"reference";ref.mkdir(parents=True,exist_ok=True)
cfg={"center":[0,0,0],"ortho_scale":1,"hair_only":True,"calibration_status":"provisional_p584_transfer","views":{}}
for v in views:
    im=mask("hair",v)
    p=np.asarray(cal["hair"][v]["projection"],float)
    # Preserve aspect and pad; do not stretch independent source.
    w,h=im.size; k=4096/max(w,h); nw,nh=round(w*k),round(h*k)
    dx,dy=(4096-nw)//2,(4096-nh)//2
    square=Image.new("L",(4096,4096));square.paste(im.resize((nw,nh),Image.Resampling.NEAREST),(dx,dy));square.save(ref/(v+".png"))
    a=p[:,:3]*scale*k; offset=(p[:,:3]@t+p[:,3])*k+np.array([dx,dy])
    pixels=float(np.linalg.norm(a[0])); right=a[0]/pixels;up=-a[1]/pixels;direction=np.cross(right,up)
    center=right*((2048-offset[0])/pixels)+up*((offset[1]-2048)/pixels)
    center+=direction*float(np.mean(points@direction))
    cfg["views"][v]={"center":center.tolist(),"ortho_scale":4096/pixels,"direction":direction.tolist(),"up":up.tolist()}
(out/"calibration.json").write_text(json.dumps(cfg,indent=2))
(out/"reference_transfer_audit.json").write_text(json.dumps({"source_run":49356233533,"artifact_id":16794571584,"source":"P584 SAM masks and prior calibration","scale":scale,"translation":t.tolist(),"bald_fit":errors,"review_only":True,"independent_landmarks_verified":False,"quality_certified":False},indent=2))
