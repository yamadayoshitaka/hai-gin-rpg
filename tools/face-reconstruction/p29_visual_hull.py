#!/usr/bin/env python3
"""P29 independent head visual-hull foundation. Outputs candidate geometry, never a release."""
import argparse, hashlib, json, math
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
import trimesh

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def load_views(path):
    spec=json.loads(path.read_text(encoding="utf-8"))
    if spec.get("units")!="m":
        raise ValueError("calibration units must be metres")
    views=[]
    for v in spec["views"]:
        if v.get("provenance") not in ("official-reference","aligned-generated-reference"):
            raise ValueError("rendered models are not independent reference images")
        source=path.parent/v["image"]; mask=path.parent/v["head_mask"]
        if digest(source)!=v["image_sha256"] or digest(mask)!=v["mask_sha256"]:
            raise ValueError("source or mask hash mismatch")
        a=np.asarray(Image.open(mask).convert("L"))>=128
        if Image.open(source).size != (a.shape[1],a.shape[0]):
            raise ValueError("image and mask dimensions differ")
        if not a.any() or a.all() or a[[0,-1],:].any() or a[:,[0,-1]].any():
            raise ValueError("mask must be nonempty and fully framed")
        P=np.asarray(v["projection"],dtype=float)
        if P.shape!=(2,4) or not np.isfinite(P).all() or np.linalg.matrix_rank(P[:,:3])!=2:
            raise ValueError("expected calibrated orthographic 2x4 matrix, metres to pixels")
        if not np.isfinite(v["azimuth"]) or not np.isfinite(v["elevation"]):
            raise ValueError("nonfinite camera angle")
        if v["elevation"] < -90 or v["elevation"] > 90:
            raise ValueError("invalid elevation")
        w=float(v.get("weight",1))
        if not 0<w<=1: raise ValueError("invalid weight")
        sdf=ndi.distance_transform_edt(a)-ndi.distance_transform_edt(~a)
        views.append((v,a,P,sdf,w))
    horiz=[v["azimuth"]%360 for v,*_ in views if abs(v["elevation"])<1]
    required=range(360)
    horizontal=[v for v,*_ in views if abs(v["elevation"])<0.1]
    for angle in required:
        matches=[v for v in horizontal if abs((v["azimuth"]-angle+180)%360-180)<0.1]
        if len(matches)!=1:
            raise ValueError(f"expected exactly one calibrated reference at azimuth {angle}")
    if len({v["image_sha256"] for v in horizontal}) != 360:
        raise ValueError("360 distinct horizontal source images required; duplicated frames prohibited")
    for elev in (-30,30):
        for angle in range(0,360,45):
            if not any(abs(v["elevation"]-elev)<0.1 and abs((v["azimuth"]-angle+180)%360-180)<0.1 for v,*_ in views):
                raise ValueError(f"missing supplemental view {angle}/{elev}")
    if not any(v["elevation"]>=20 for v,*_ in views) or not any(v["elevation"]<=-20 for v,*_ in views):
        raise ValueError("missing elevated/depressed reference")
    return spec,views

def project(points,P):
    return points@P[:,:3].T+P[:,3]

def sample_fields(points,views,shape):
    field=None
    for v,mask,P,sdf,w in views:
        xy=project(points,P)
        z=ndi.map_coordinates(sdf,[xy[:,1],xy[:,0]],order=1,mode="constant",cval=-max(mask.shape))
        # Convert pixel distances to approximate metric distances.
        scale=np.mean(np.linalg.norm(P[:,:3],axis=1))
        sample=(z/scale).reshape(shape).astype(np.float32)
        field=sample if field is None else np.minimum(field,sample)
    return field

def raster(mesh,P,shape):
    xy=project(mesh.vertices,P)
    im=Image.new("1",(shape[1],shape[0]))
    from PIL import ImageDraw
    d=ImageDraw.Draw(im)
    for face in mesh.faces:
        d.polygon([tuple(xy[i]) for i in face],fill=1)
    return np.asarray(im,dtype=bool)

def measure(mesh,views):
    rows=[]
    for v,mask,P,_,w in views:
        r=raster(mesh,P,mask.shape)
        union=np.count_nonzero(r|mask)
        iou=np.count_nonzero(r&mask)/max(1,union)
        rows.append({"azimuth":v["azimuth"],"elevation":v["elevation"],"iou":float(iou),"weight":w})
    return rows

def candidate(field,origin,step,sigma,offset):
    f=ndi.gaussian_filter(field,sigma=sigma) if sigma else field
    if not (f.min()<offset<f.max()): return None
    inside=f>offset
    if any(np.take(inside,i,axis=a).any() for a in range(3) for i in (0,-1)):
        return None
    verts,faces,_,_=marching_cubes(f,level=offset,spacing=tuple(step),allow_degenerate=False)
    mesh=trimesh.Trimesh(vertices=verts+origin,faces=faces,process=True)
    trimesh.repair.fix_normals(mesh)
    if not mesh.is_watertight or not mesh.is_winding_consistent or mesh.body_count!=1 or mesh.volume<=0:
        return None
    return mesh

def audit_360(mesh):
    # Geometry-only projection coverage; no reference truth for unobserved views.
    center=mesh.bounds.mean(axis=0); extent=max(mesh.extents)*1.2
    out=[]
    for e in (0,30,-30,60,-60,90,-90):
        for a in (range(360) if e==0 else range(0,360,15)):
            t,p=np.deg2rad([a,e])
            right=np.array([np.cos(t),0,-np.sin(t)])
            up=np.array([-np.sin(p)*np.sin(t),np.cos(p),-np.sin(p)*np.cos(t)])
            P=np.stack([right,-up])*(128/extent)
            P=np.column_stack([P,np.array([64,64])-P@center])
            r=raster(mesh,P,(128,128))
            out.append({"azimuth":a,"elevation":e,"pixels":int(r.sum()),"components":int(ndi.label(r)[1]),"holes":int((ndi.binary_fill_holes(r)&~r).sum())})
    return out

# Each anatomical landmark is annotated in the source image pixel coordinates.
# No inferred hidden point or previous mesh rendering is accepted as an observation.
REGIONS={
    "jaw": ("jaw_left","jaw_right","chin","submental"),
    "neck": ("neck_front","neck_back","neck_left","neck_right"),
    "face": ("nose_tip","mouth_left","mouth_right","eye_left","eye_right"),
    "ear": ("ear_left","ear_right"),
}
def triangulate_landmarks(views, max_error_px=4.0):
    targets={}
    for region,names in REGIONS.items():
        for name in names:
            obs=[]
            for v,mask,P,sdf,w in views:
                q=v.get("landmarks_px",{}).get(name)
                if q is None: continue
                q=np.asarray(q,dtype=float)
                if q.shape!=(2,) or not np.isfinite(q).all() or not (0<=q[0]<mask.shape[1] and 0<=q[1]<mask.shape[0]):
                    raise ValueError(f"invalid landmark {name}")
                obs.append((P,q,w))
            if len(obs)<3:
                raise ValueError(f"{name}: at least three visible calibrated observations required")
            A=np.concatenate([P[:,:3]*np.sqrt(w) for P,q,w in obs])
            b=np.concatenate([(q-P[:,3])*np.sqrt(w) for P,q,w in obs])
            p,_,rank,sv=np.linalg.lstsq(A,b,rcond=None)
            if rank!=3 or sv[-1]/sv[0]<0.05:
                raise ValueError(f"{name}: ill-conditioned triangulation")
            residual=np.array([np.linalg.norm(P[:,:3]@p+P[:,3]-q) for P,q,w in obs])
            if np.max(residual)>max_error_px:
                raise ValueError(f"{name}: inconsistent source annotations, worst {residual.max():.2f}px")
            targets[name]=(region,p,obs)
    return targets

def landmark_scores(mesh,anchors,targets):
    scores={k:[] for k in REGIONS}
    for name,(region,p,obs) in targets.items():
        x=mesh.vertices[anchors[name]]
        scores[region].extend(float(np.linalg.norm(P[:,:3]@x+P[:,3]-q)) for P,q,w in obs)
    return {k:float(np.sqrt(np.mean(np.square(v)))) for k,v in scores.items()}

def refine_regions(mesh,views,targets,iterations):
    from scipy.spatial import cKDTree
    anchors={n:int(cKDTree(mesh.vertices).query(p)[1]) for n,(_,p,_) in targets.items()}
    if len(set(anchors.values()))!=len(anchors):
        raise RuntimeError("landmark anchors collide: increase base resolution or correct input")
    base_rows=measure(mesh,views)
    rows=base_rows
    scores=landmark_scores(mesh,anchors,targets)
    history=[]
    # Prioritize jaw and neck in 70 of 100 attempts. Each accepted state feeds the next.
    schedule=["jaw","neck","jaw","neck","jaw","neck","jaw","face","ear","face"]
    radius_by_region={"jaw":.025,"neck":.028,"face":.014,"ear":.014}
    for i in range(iterations):
        region=schedule[i%len(schedule)]
        radius=radius_by_region[region]
        verts=np.asarray(mesh.vertices).copy()
        delta=np.zeros_like(verts); weights=np.zeros(len(verts))
        for name,(r,p,obs) in targets.items():
            if r!=region: continue
            anchor=anchors[name]; x=verts[anchor]
            d=np.linalg.norm(verts-x,axis=1)/radius
            # Compact support prevents global smoothing of the other facial regions.
            w=np.maximum(0,1-d*d)**2
            delta+=w[:,None]*(p-x)
            weights+=w
        step=.35*(.75**((i//10)%5))
        proposed=verts+step*delta/np.maximum(1.,weights)[:,None]
        trial=trimesh.Trimesh(vertices=proposed,faces=mesh.faces.copy(),process=False)
        rec={"iteration":i+1,"region":region,"step":step,"before_rmse_px":scores.copy(),"accepted":False}
        # Keep topology and reject inverted or collapsed local faces.
        if (not trial.is_watertight or not trial.is_winding_consistent or trial.volume<=0
            or np.any(trial.area_faces<1e-12) or np.any(np.sum(trial.face_normals*mesh.face_normals,axis=1)<.1)):
            rec["status"]="invalid_geometry"; history.append(rec); continue
        candidate_scores=landmark_scores(trial,anchors,targets)
        rec["candidate_rmse_px"]=candidate_scores
        if candidate_scores[region]>=scores[region]-1e-6 or any(candidate_scores[k]>scores[k]+.1 for k in scores if k!=region):
            rec["status"]="regional_error_not_improved"; history.append(rec); continue
        cand_rows=measure(trial,views)
        rec["mean_iou"]=float(np.mean([v["iou"] for v in cand_rows]))
        rec["worst_iou"]=min(v["iou"] for v in cand_rows)
        # Limit drift relative to both last accepted state and the initial measured hull.
        if any(a["iou"]<b["iou"]-.002 or a["iou"]<c["iou"]-.005 for a,b,c in zip(cand_rows,rows,base_rows)):
            rec["status"]="silhouette_regression"; history.append(rec); continue
        mesh,rows,scores=trial,cand_rows,candidate_scores
        rec["accepted"]=True; rec["status"]="accepted"; history.append(rec)
    return mesh,rows,scores,history

def run(manifest,out,resolution=96,iterations=100):
    spec,views=load_views(manifest)
    if not 48<=resolution<=160 or iterations!=100:
        raise ValueError("resolution 48..160; exactly 100 candidate evaluations required")
    bounds=np.asarray(spec["bounds_m"],dtype=float)
    if bounds.shape!=(2,3) or not np.isfinite(bounds).all() or np.any(bounds[1]<=bounds[0]):
        raise ValueError("invalid bounds")
    axes=[np.linspace(a,b,resolution) for a,b in zip(*bounds)]
    step=(bounds[1]-bounds[0])/(resolution-1)
    pts=np.stack(np.meshgrid(*axes,indexing="ij"),axis=-1).reshape(-1,3)
    field=sample_fields(pts,views,(resolution,)*3)
    targets=triangulate_landmarks(views)
    if any(np.any(p<bounds[0]) or np.any(p>bounds[1]) for _,p,_ in targets.values()):
        raise ValueError("anatomical landmark outside reconstruction bounds")
    mesh=candidate(field,bounds[0],step,.4,0.)
    if mesh is None: raise RuntimeError("no valid independent head hull")
    mesh,rows,region_scores,history=refine_regions(mesh,views,targets,iterations)
    accepted=[h["iteration"] for h in history if h["accepted"]]
    index=accepted[-1] if accepted else 0
    out.mkdir(parents=True,exist_ok=True)
    mesh.export(out/"head_geometry_CANDIDATE.glb")
    report={"id":spec["id"],"source_manifest_sha256":digest(manifest),"reference_views":rows,"history":history,"best_iteration":index,"regional_rmse_px":region_scores,"accepted_iterations":len(accepted),"geometry_360":audit_360(mesh),"vertices":len(mesh.vertices),"faces":len(mesh.faces),"watertight":bool(mesh.is_watertight),"releaseApproved":False,"unverified":["facial concavities and anatomy","jaw/neck separation","UV and PBR","hair/beard","eyes and oral cavity","morphs and speech","actual visual approval"]}
    (out/"audit.json").write_text(json.dumps(report,indent=2),encoding="utf-8")
    (out/"measurements.json").write_text(json.dumps({"id":spec["id"],"bounds_m":mesh.bounds.tolist(),"extent_m":mesh.extents.tolist(),"views":[{"azimuth":v["azimuth"],"elevation":v["elevation"],"projection":P.tolist(),"mask_sha256":v["mask_sha256"],"boundary_pixels":np.argwhere(mask^ndi.binary_erosion(mask)).tolist()} for v,mask,P,_,_ in views]},indent=2),encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("manifest",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--resolution",type=int,default=96)
    p.add_argument("--iterations",type=int,default=100)
    a=p.parse_args()
    run(a.manifest,a.out,a.resolution,a.iterations)
