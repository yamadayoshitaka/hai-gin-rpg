import json
from pathlib import Path
import bpy
import numpy as np
import cv2
from calibration import calibrate
from geometry import carve,surface
from regression import evaluate
from output import reviews

def preview(cells,root):
    root=Path(root)
    out=root/"provisional_head"
    out.mkdir(parents=True,exist_ok=True)
    views={}
    for c in cells:
        if c["group"]!="bald" or not c.get("geometry_reference"):
            continue
        mask=cv2.imread(str(root/"mask_review"/c["id"]/"mask.png"),0)
        if mask is None:
            continue
        y,x=np.nonzero(mask)
        if not len(x): continue
        # Provisional normalization, not physical measurement.
        span=max(1,int(y.max()-y.min()+1))
        scale=span/.24
        origin=[float((x.min()+x.max())/2),float(y.max()-scale*.12)]
        projection,direction=calibrate(c["direction"],origin,scale)
        views[c["direction"]]={"mask":mask,"projection":projection,"direction":direction}
    if not {"front","back","left","right"}.issubset(views):
        raise ValueError("Insufficient valid cardinal head silhouettes")
    # Top/bottom use independent image scale; exclude until cross-view calibration is verified.
    used={k:v for k,v in views.items() if k not in ("top","bottom")}
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    from scipy.ndimage import label
    bounds=[[-.16,.16],[-.16,.16],[-.13,.13]]
    accepted=[]
    stages=[]
    previous=None
    for name in ("front","left","back","right","front_left","front_right"):
        if name not in used: continue
        v=used[name]
        trial=accepted+[(v["mask"],v["projection"])]
        candidate,axes=carve(trial,bounds,resolution=192)
        count=int(candidate.sum())
        labels,n=label(candidate)
        sizes=np.bincount(labels.ravel()); sizes[0]=0
        largest=int(sizes.max())
        ratio=count/max(1,previous or count)
        ok=count>0 and largest/max(1,count)>.97 and ratio>.10
        stages.append({"direction":name,"voxels":count,"retained":ratio,"largest_component":largest/max(1,count),"accepted":bool(ok)})
        if ok:
            accepted=trial
            occupancy=candidate
            previous=count
        del labels,candidate
    (out/"carving_stages.json").write_text(json.dumps(stages,indent=2))
    if len(accepted)<2: raise ValueError("Insufficient coherent carving views")
    rejected=[s["direction"] for s in stages if not s["accepted"]]
    print("Rejected carving references (review only):",rejected,flush=True)
    if not occupancy.any(): raise ValueError("Empty provisional visual hull")
    head=surface("provisional_head",occupancy,axes)
    bpy.context.view_layer.objects.active=head
    head.select_set(True)
    smooth=head.modifiers.new("Conservative voxel smoothing","SMOOTH")
    smooth.factor=.5
    smooth.iterations=18
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    bpy.ops.wm.save_as_mainfile(filepath=str((out/"head.blend").resolve()))
    bpy.ops.object.select_all(action="DESELECT")
    head.select_set(True)
    bpy.context.view_layer.objects.active=head
    bpy.ops.export_scene.gltf(filepath=str(out/"head_review_only.glb"),export_format="GLB",use_selection=True)
    import gc
    # Preserve full-resolution masks on disk; bound diagnostic working memory.
    for v in views.values():
        mask=v["mask"]
        h,w=mask.shape
        factor=1.0
        v["mask"]=cv2.resize(mask,(round(w*factor),round(h*factor)),interpolation=cv2.INTER_NEAREST)
        v["projection"]=v["projection"]*factor
    used=views
    gc.collect()
    cv2.setNumThreads(1)
    print("P580: starting bounded preview regression",flush=True)
    from regression import regress
    from calibration import propose
    correction=regress([head],used,propose,out/"regression",limit=1000,seconds=120,threshold=.95)
    scores=correction["reference_views"]
    bpy.ops.wm.save_as_mainfile(filepath=str((out/"head.blend").resolve()))
    bpy.ops.export_scene.gltf(filepath=str(out/"head_review_only.glb"),export_format="GLB",use_selection=True)
    expected={c["direction"] for c in cells if c["group"]=="bald" and c.get("geometry_reference")}
    gate=set(scores)==expected and all(v["iou"]>=.95 for v in scores.values())
    (out/"audit.json").write_text(json.dumps({"scores":scores,"correction":correction,"silhouette_gate":gate,"threshold":.95,"missing":sorted(expected-set(scores)),"used":list(used),"calibration":"estimated bottom-aligned bbox normalization","rejected_carving_views":rejected,"carving_stages":stages,"releaseApproved":False},indent=2))
    print("P580: starting preview renders",flush=True)
    from cpu_review import render_reviews
    render_reviews(head,cells,out,used)
    from hair_preview import preview_hair
    hair_report=preview_hair(head,cells,root)
    return {"head_gate":gate,"hair":hair_report,"releaseApproved":False}
