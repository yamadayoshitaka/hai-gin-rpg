"""Content-addressed head checkpoint; only completed snapshots are reusable."""
import hashlib,json,os,shutil
from pathlib import Path
import numpy as np

def location(cells,facial):
    import bpy
    root=Path(cells[0]["processed_file"]).parent
    h=hashlib.sha256()
    h.update(bpy.app.version_string.encode())
    h.update(json.dumps(facial,sort_keys=True).encode())
    for c in cells:
        if c["group"]=="bald":
            h.update(c["id"].encode()); h.update(Path(c["processed_file"]).read_bytes())
    for name in ("p581_silhouette_fit","head_checkpoint","calibration","masks","geometry","regression","joint_recovery","regional_contours","contour_volume","face_recess","face_components","texture","projected_color","source_measure","recognition"):
        h.update(Path(__file__).with_name(name+".py").read_bytes())
    return root.parent/"p581-head-cache"/h.hexdigest(),root

def save(cells,facial,obj,components,front,out):
    import bpy
    dest,root=location(cells,facial)
    if (dest/"complete.json").exists(): return
    tmp=dest.with_name(dest.name+".tmp")
    shutil.rmtree(tmp,ignore_errors=True); tmp.mkdir(parents=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(tmp/"head.blend"),copy=True)
    for name in ("head_review.glb","face_parts_review.glb","review_cameras.json"):
        if (out/name).exists(): shutil.copy2(out/name,tmp/name)
    np.savez_compressed(tmp/"front.npz",**{k:v for k,v in front.items() if isinstance(v,np.ndarray)})
    (tmp/"complete.json").write_text(json.dumps({"head":obj.name,"components":[o.name for o in components]}))
    if dest.exists(): shutil.rmtree(dest)
    tmp.rename(dest)

def restore(cells,facial):
    import bpy
    dest,root=location(cells,facial)
    if not all((dest/n).is_file() for n in ("complete.json","head.blend","front.npz","head_review.glb")): return None
    meta=json.loads((dest/"complete.json").read_text())
    bpy.ops.wm.open_mainfile(filepath=str(dest/"head.blend"))
    obj=bpy.data.objects[meta["head"]]; components=[bpy.data.objects[n] for n in meta["components"]]
    out=root/"joint_head_review"; out.mkdir(exist_ok=True)
    for name in ("head_review.glb","face_parts_review.glb","review_cameras.json"):
        if (dest/name).exists(): shutil.copy2(dest/name,out/name)
    with np.load(dest/"front.npz") as data: front={k:data[k] for k in data.files}
    from full_review import run
    return {"passed":False,"checkpoint":"head_restored","full_review":run(obj,components,cells,root,front)}
