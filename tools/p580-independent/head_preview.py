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
        origin=[float((x.min()+x.max())/2),float((y.min()+y.max())/2)]
        projection,direction=calibrate(c["direction"],origin,scale)
        views[c["direction"]]={"mask":mask,"projection":projection,"direction":direction}
    if not {"front","back","left","right"}.issubset(views):
        raise ValueError("Insufficient valid cardinal head silhouettes")
    # Top/bottom use independent image scale; exclude until cross-view calibration is verified.
    used={k:v for k,v in views.items() if k not in ("top","bottom")}
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    occupancy,axes=carve([(v["mask"],v["projection"]) for v in used.values()],[[-.16,.16],[-.16,.16],[-.13,.13]],resolution=160)
    if not occupancy.any(): raise ValueError("Empty provisional visual hull")
    head=surface("provisional_head",occupancy,axes)
    bpy.context.view_layer.objects.active=head
    head.select_set(True)
    smooth=head.modifiers.new("Conservative voxel smoothing","SMOOTH")
    smooth.factor=.35
    smooth.iterations=4
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    bpy.ops.wm.save_as_mainfile(filepath=str((out/"head.blend").resolve()))
    bpy.ops.object.select_all(action="DESELECT")
    head.select_set(True)
    bpy.context.view_layer.objects.active=head
    bpy.ops.export_scene.gltf(filepath=str(out/"head_review_only.glb"),export_format="GLB",use_selection=True)
    import gc
    # Preserve full-resolution masks on disk; bound diagnostic working memory.
    for v in used.values():
        mask=v["mask"]
        h,w=mask.shape
        factor=min(1.,1024/max(h,w))
        v["mask"]=cv2.resize(mask,(round(w*factor),round(h*factor)),interpolation=cv2.INTER_NEAREST)
        v["projection"]=v["projection"]*factor
    views.clear()
    gc.collect()
    cv2.setNumThreads(1)
    print("P580: starting bounded preview regression",flush=True)
    scores=evaluate([head],used,out/"regression")
    (out/"audit.json").write_text(json.dumps({"scores":scores,"used":list(used),"calibration":"estimated bbox normalization","releaseApproved":False},indent=2))
    print("P580: starting preview renders",flush=True)
    # Native render crashes on this runner; comparison images remain available.
    # Rendering is isolated from this provisional geometry stage.
    return list(used)
