#!/usr/bin/env python3
"""One-input independent reconstruction orchestrator. Geometry candidate only.
Backend contract: command argv + [input_image, work_directory], produces views.json.
Generated views are hypotheses, not ground truth. No prior GLB is read.
"""
import argparse, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
import cv2
from scipy.ndimage import distance_transform_edt, map_coordinates, gaussian_filter
from skimage.measure import marching_cubes
import trimesh


def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,d):
    t=p.with_suffix(p.suffix+'.tmp'); t.write_text(json.dumps(d,indent=2,allow_nan=False)); t.replace(p)
def raster(x,f,P,shape):
    q=np.round((x@P[:,:3].T+P[:,3])*256).astype(np.int32)
    m=np.zeros(shape,np.uint8)
    for tri in q[f]: cv2.fillConvexPoly(m,tri,1,shift=8)
    return m.astype(bool)
def score(x,f,views):
    vals=[]
    for v,m,P in views:
        r=raster(x,f,P,m.shape); union=(r|m).sum(); vals.append(float((r&m).sum()/max(union,1)))
    return vals

def main(source,work,backend=None,res=64,synthetic=False):
    source=Path(source).resolve(); work=Path(work).resolve(); work.mkdir(parents=True,exist_ok=True)
    if cv2.imread(str(source)) is None: raise ValueError('input image unreadable')
    manifest=work/'views.json'; audit=work/'audit.json'; output=work/'head_geometry_CANDIDATE.glb'
    output.unlink(missing_ok=True)
    if not manifest.exists():
        if not backend:
            write(audit,dict(status='blocked_view_backend',source_sha256=sha(source),candidate_evaluations=0,silhouette_renders=0,releaseApproved=False))
            raise RuntimeError('calibrated identity-consistent multi-view generator not configured')
        subprocess.run(backend+[str(source),str(work)],check=True)
    d=json.loads(manifest.read_text()); digest=sha(manifest)
    if d['source_sha256']!=sha(source): raise ValueError('views source mismatch')
    bounds=np.asarray(d['bounds_m'],float)
    if bounds.shape!=(2,3) or not np.isfinite(bounds).all() or np.any(bounds[1]<=bounds[0]): raise ValueError('invalid bounds')
    views=[]; hashes=set(); horiz=set(); high=set(); low=set()
    for v in d['views']:
        provenance=v['provenance']; allowed={'synthetic-test'} if synthetic else {'official-reference','aligned-generated-reference'}
        if provenance not in allowed: raise ValueError('invalid provenance')
        ip=work/v['image']; mp=work/v['mask']; h=sha(ip)
        if h!=v['image_sha256'] or sha(mp)!=v['mask_sha256'] or h in hashes: raise ValueError('reference hash mismatch or duplicate')
        hashes.add(h); im=cv2.imread(str(ip)); m=cv2.imread(str(mp),0)
        if im is None or m is None or im.shape[:2]!=m.shape: raise ValueError('invalid image or mask')
        m=m>127; P=np.asarray(v['projection'],float)
        if not m.any() or m.all() or m[[0,-1]].any() or m[:,[0,-1]].any(): raise ValueError('mask not fully framed')
        if P.shape!=(2,4) or not np.isfinite(P).all() or np.linalg.matrix_rank(P[:,:3])!=2: raise ValueError('invalid camera')
        angle=float(v['azimuth']); elev=float(v['elevation']);
        if not np.isfinite([angle,elev]).all() or not -90<=elev<=90: raise ValueError('invalid view angles')
        a=int(round(angle))%360
        if abs((angle-a+180)%360-180)<.1:
            if abs(elev)<.1: horiz.add(a)
            if abs(elev-30)<.1: high.add(a)
            if abs(elev+30)<.1: low.add(a)
        views.append((v,m,P))
    if not synthetic and (horiz!=set(range(360)) or not set(range(0,360,45))<=high or not set(range(0,360,45))<=low): raise ValueError('360 horizontal and 16 supplemental reference views required')
    if len(views)<6 or not high or not low: raise ValueError('insufficient independent views')
    # Independent bald head construction from calibrated silhouette intersection.
    axes=[np.linspace(a,b,res) for a,b in zip(*bounds)]; step=(bounds[1]-bounds[0])/(res-1)
    pts=np.stack(np.meshgrid(*axes,indexing='ij'),-1).reshape(-1,3)
    field=np.full(len(pts),np.inf,np.float32)
    for v,m,P in views:
        sdf=distance_transform_edt(m)-distance_transform_edt(~m); q=pts@P[:,:3].T+P[:,3]
        dist=map_coordinates(sdf,[q[:,1],q[:,0]],order=1,mode='constant',cval=-max(m.shape))/np.linalg.norm(P[:,:3],axis=1).mean()
        np.minimum(field,dist,out=field)
    field=field.reshape((res,)*3); best=None; history=[]; render_count=0
    # Small actual raster candidate search, not a claim of dense anatomical or photorealistic evaluation.
    for sigma,offset in [(0,0),(.5,0),(1,0),(.5,-.0005),(.5,.0005)]:
        z=gaussian_filter(field,sigma) if sigma else field
        if not z.min()<offset<z.max() or any(np.take(z,i,axis=a).max()>=offset for a in range(3) for i in (0,-1)): continue
        x,f,_,_=marching_cubes(z,level=offset,spacing=step,allow_degenerate=False)
        mesh=trimesh.Trimesh(x+bounds[0],f,process=True); trimesh.repair.fix_normals(mesh)
        if not mesh.is_watertight or mesh.body_count!=1 or not mesh.is_winding_consistent: continue
        values=score(mesh.vertices,mesh.faces,views); render_count+=len(views)
        accepted=best is None or (all(a>=b-1e-9 for a,b in zip(values,best[1])) and np.mean(values)>np.mean(best[1])+1e-9)
        history.append(dict(sigma=sigma,offset_m=offset,mean_iou=float(np.mean(values)),worst_iou=min(values),accepted=bool(accepted)))
        if accepted: best=(mesh,values)
    if best is None: raise RuntimeError('no valid closed candidate')
    mesh,values=best; mesh.export(output)
    report=dict(status='geometry_candidate_only',synthetic_test=synthetic,source_sha256=sha(source),manifest_sha256=digest,source_glb_used=False,reference_views=len(views),candidate_evaluations=len(history),silhouette_renders=render_count,photorealistic_renders=0,mean_iou=float(np.mean(values)),worst_iou=min(values),vertices=len(mesh.vertices),faces=len(mesh.faces),watertight=bool(mesh.is_watertight),history=history,output_sha256=sha(output),releaseApproved=False,missing=['identity-preserving view generator integration','region/part correspondences','facial concavities and neck anatomy','UV/PBR','independent hair','eye/oral meshes','morphs and speech','visual approval'])
    write(audit,report); return report

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('image'); p.add_argument('work'); p.add_argument('--backend-json'); p.add_argument('--resolution',type=int,default=64); p.add_argument('--synthetic-test',action='store_true'); a=p.parse_args()
    if not 32<=a.resolution<=160: p.error('resolution 32..160')
    print(json.dumps(main(a.image,a.work,json.loads(a.backend_json) if a.backend_json else None,a.resolution,a.synthetic_test),indent=2))
