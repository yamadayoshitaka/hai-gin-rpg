"""Landmark-registered assembly references and conservative silhouette fitting."""
import numpy as np, cv2, json
from pathlib import Path
from scipy.ndimage import distance_transform_edt
from recognition import recognize
from calibration import calibrate

def register(cells,root,front):
    import mediapipe as mp
    refs={}; evidence={}
    stable=[33,263,168,1,152]
    def detect(rgb,det):
        scale=min(1.,1024/max(rgb.shape[:2]))
        return recognize(cv2.resize(rgb,None,fx=scale,fy=scale),det)[0]/scale
    with mp.solutions.face_mesh.FaceMesh(static_image_mode=True,max_num_faces=1,refine_landmarks=True,min_detection_confidence=.7) as det:
        for c in cells:
            if c["group"]!="assy" or not c.get("geometry_reference"): continue
            d=c.get("direction")
            bald=next((b for b in cells if b["group"]=="bald" and b.get("direction")==d and b.get("geometry_reference")),None)
            if bald is None: continue
            cameras=json.loads((Path(root)/"joint_head_review"/"review_cameras.json").read_text())
            if d not in cameras: continue
            rgb=cv2.cvtColor(cv2.imread(c["processed_file"]),cv2.COLOR_BGR2RGB)
            try:
                x=detect(cv2.cvtColor(cv2.imread(bald["processed_file"]),cv2.COLOR_BGR2RGB),det)[stable]
                y=detect(rgb,det)[stable]
            except (ValueError,TypeError): continue
            xc=x-x.mean(0); yc=y-y.mean(0)
            s=float((xc*yc).sum()/max((xc*xc).sum(),1e-9))
            if s<=0: continue
            shift=y.mean(0)-s*x.mean(0)
            error=float(np.linalg.norm(x*s+shift-y,axis=1).max()/max(np.ptp(y,axis=0).max(),1))
            if error>.08: continue
            p=np.asarray(cameras[d]["projection"])*s; p[:,3]+=shift
            from masks import head_silhouette
            try: mask,_=head_silhouette(rgb)
            except ValueError: continue
            refs[d]={"projection":p,"mask":mask,"direction":np.asarray(cameras[d]["direction"])}
            evidence[d]={"projection":p.tolist(),"landmark_error":error,"scale":s}
    out=Path(root)/"hair_measurement"; out.mkdir(exist_ok=True)
    (out/"registered_assembly.json").write_text(json.dumps(evidence,indent=2))
    return refs

def fit(head,parts,refs,root):
    from regression import evaluate
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    import bpy
    if len(refs)<2: return {"status":"blocked_insufficient_registered_views","views":list(refs)}
    small={}
    for k,v in refs.items():
        m=v["mask"]; s=min(1.,768/max(m.shape))
        small[k]={**v,"mask":cv2.resize(m.astype(np.uint8),(round(m.shape[1]*s),round(m.shape[0]*s)),interpolation=cv2.INTER_NEAREST),"projection":v["projection"]*s}
    def score(): return evaluate([head]+parts,small)
    initial=score(); current=initial
    tree=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
    history=[]
    for ob in parts:
        if ob.name.startswith(("hair_ribbon","hair_clasp","scalp_lock_")): continue
        if ob.data.shape_keys: continue
        base=np.array([tuple(v.co) for v in ob.data.vertices]); center=base.mean(0)
        best=base.copy()
        for axis in range(3):
            for factor in (.85,1.15):
                trial=best.copy(); trial[:,axis]=center[axis]+(trial[:,axis]-center[axis])*factor
                # Reject newly introduced scalp penetration.
                def inside(points):
                    n=0
                    for p in points[::max(1,len(points)//256)]:
                        h,normal,_,_=tree.find_nearest(Vector(p))
                        if h is not None and (Vector(p)-h).dot(normal)<-.0005: n+=1
                    return n
                if inside(trial)>inside(best): continue
                ob.data.vertices.foreach_set("co",trial.astype(np.float32).ravel()); ob.data.update()
                candidate=score()
                if all(candidate[k]["iou"]>=current[k]["iou"]-.001 for k in current) and sum(v["iou"] for v in candidate.values())>sum(v["iou"] for v in current.values())+.0001:
                    best=trial; current=candidate; history.append([ob.name,axis,factor])
                ob.data.vertices.foreach_set("co",best.astype(np.float32).ravel()); ob.data.update()
        if ob.data.shape_keys:
            delta=best-base
            for key in ob.data.shape_keys.key_blocks:
                xyz=np.array([tuple(v.co) for v in key.data])
                key.data.foreach_set("co",(xyz+delta).astype(np.float32).ravel())
    return {"status":"candidate_fit","before":initial,"after":current,"accepted":history,"semantic_verified":False}
