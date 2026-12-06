"""P392 bounded image correction and scalp-ratio registration inside Blender."""
import bpy,math,os,json
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
def correct_rgb(rgb,mask,points=None):
    # Remove low-frequency lighting and narrow dark skin creases only.
    # Preserve measured eye/lip boundaries; no hallucinated native detail.
    x=np.asarray(rgb,dtype=np.float32)/255.;m=np.asarray(mask,bool)
    if not m.any():return np.asarray(rgb,dtype=np.uint8)
    l=x@np.array([.2126,.7152,.0722],dtype=np.float32)
    sigma=max(1.5,min(x.shape[:2])*.035)
    smooth=ndi.gaussian_filter(l*m,sigma)/np.maximum(ndi.gaussian_filter(m.astype(np.float32),sigma),.001)
    med=float(np.median(l[m]));gain=np.clip((med/np.maximum(smooth,.08))**.45,.83,1.23)
    local=ndi.gaussian_filter(l,1.1);dark=np.clip(local-l,0,.10)
    skin=(x[:,:,0]>x[:,:,2]*1.08)&(x[:,:,0]>.23)&m
    safe=skin&ndi.binary_erosion(m,iterations=2)
    if points is not None:
        yy,xx=np.indices(m.shape)
        for ids in ([33,133,159,145],[263,362,386,374],[61,291,13,14]):
            q=points[ids,:2];c=q.mean(axis=0);r=np.maximum(np.ptp(q,axis=0)*.66,2)
            safe&=(((xx-c[0])/r[0])**2+((yy-c[1])/r[1])**2>1)
    out=x.copy();out[safe]=np.clip(x[safe]*gain[safe,None]+.55*dark[safe,None],0,1)
    return np.uint8(np.clip(out*255,0,255))
def corrected_views(rawviews,L,O):
    out=[];report={}
    for v,axis,cam,rgb,mask in rawviews:
        n=next((k for k in L if k.startswith("bald_") and {"bald_front":0,"bald_left45":45,"bald_left90":90,"bald_back":180,"bald_right90":270,"bald_right45":315}.get(k)==v["angle"]),None)
        pts=np.asarray(L[n]["points"]) if n and L[n].get("detected") else None
        # q RGB/mask are native coordinates; detector returns native coords.
        corr=correct_rgb(rgb,mask>.5,pts);out.append((v,axis,cam,corr.astype(np.float32),mask))
        p=O/("corrected_source_"+str(v["angle"])+".png");im=Image.fromarray(corr);scale=2048/max(im.size)
        im.resize(tuple(round(i*scale) for i in im.size),Image.Resampling.LANCZOS).save(p)
        report[str(v["angle"])]={"native":list(im.size),"corrected_preview_long_edge":2048,"true_new_detail":False,"mean_rgb_change":float(np.mean(np.abs(corr.astype(float)-rgb)))}
    (O/"p392_image_audit.json").write_text(json.dumps(report,indent=2));return out
def register(views,headV,O,montage):
    source=Path(os.environ["FACE_SHEET"]).parent/"hair_only";cfg=json.loads((source/"manifest.json").read_text())
    result=[];records={};pics=[]
    for n,v in views.items():
        if n not in cfg["views"]:continue
        im=Image.open(source/cfg["views"][n]["image"]).convert("RGBA");arr=np.array(im);m=arr[:,:,3]>127
        yy,xx=np.nonzero(m);y0=float(yy.min());height=float(np.ptp(yy)+1);a=math.radians(v["a"]);axis=np.array([math.cos(a),math.sin(a),0])
        # Measure actual finished bald scalp cross-sections, not a donor.
        z=np.linspace(.72,.94,12);sp=[]
        for q in z:
            sel=headV[abs(headV[:,2]-q)<.025]@axis;sp.append(np.ptp(sel) if len(sel)>2 else np.nan)
        sp=np.array(sp);ok=np.isfinite(sp);assert ok.sum()>=5
        sp=np.interp(z,z[ok],sp[ok])*v["h"]
        rawwidth=[];rawcenter=[]
        for row in m:
            x=np.flatnonzero(row);rawwidth.append(float(x[-1]-x[0]+1) if len(x)>4 else np.nan);rawcenter.append(float((x[-1]+x[0])/2) if len(x)>4 else np.nan)
        rw=np.asarray(rawwidth);rc=np.asarray(rawcenter);valid=np.flatnonzero(np.isfinite(rw))
        rw=np.interp(np.arange(len(rw)),valid,rw[valid]);rc=np.interp(np.arange(len(rc)),valid,rc[valid])
        sample=rw[int(y0+height*.12):max(int(y0+height*.29),int(y0+height*.12)+1)]
        seed=float(np.median(sp)/max(1,np.median(sample))*1.08);best=None
        # Joint scale and crown clearance fit. Source has no visible ears:
        # the ear/nape ratio is inferred, never advertised as measured.
        for scale in seed*np.linspace(.78,1.25,32):
            for lift in np.linspace(.012,.075,12):
                rows=y0+(1-z+lift)*v["h"]/scale
                pred=np.interp(rows,np.arange(len(rw)),rw)*scale
                err=float(np.mean((pred-sp*1.08)**2)/max(1,np.mean(sp**2))+.07*((scale/seed)-1)**2)
                if best is None or err<best[0]:best=(err,float(scale),float(lift),rows)
        err,scale,lift,rows=best;c=float(np.median(np.interp(rows,np.arange(len(rc)),rc)))
        off=np.array([v["cx"]-c*scale,v["q"]["top"]-lift*v["h"]-y0*scale])
        rgb=arr[:,:,:3].copy();rgb[~m]=[32,32,35]
        result.append({"name":n,"angle":v["a"],"rgb":rgb,"mask":m,"scale":scale,"offset":off,"registration":"P392 measured cranial section ratio","error":err})
        records[n]={"scale":scale,"offset":off.tolist(),"fit_loss":err,"scalp_sections":sp.tolist(),"crown_lift":lift,"ear_nape_reference_inferred":True}
        k=v["h"]/400;af=(k/scale,0,(v["cx"]-k*256-off[0])/scale,0,k/scale,(v["q"]["top"]-k*50-off[1])/scale)
        bald=Image.fromarray(v["q"]["rgb"]).transform((512,512),Image.Transform.AFFINE,(k,0,v["cx"]-k*256,0,k,v["q"]["top"]-k*50),Image.Resampling.BICUBIC).convert("RGBA")
        mix=bald.copy();mix.alpha_composite(im.transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.BICUBIC));pics.extend([(bald,n+" scalp"),(mix,n+" ratio overlay")])
    assert len(result)>=3
    (O/"p392_registration.json").write_text(json.dumps(records,indent=2));montage(pics,"p392_registration_review.jpg",cols=4)
    return result
def refine_face(head,neck,target,seam,O):
    # Dense Catmull-Clark on head only with linear boundary preservation.
    # The split rim must keep identical coordinates. Instead subdivide
    # before splitting in base; here sharpen a bounded neighborhood using
    # measured landmark curves and displacement regularization.
    V=np.array([tuple(head.matrix_world@v.co) for v in head.data.vertices]);F=[tuple(p.vertices) for p in head.data.polygons]
    tree=BVHTree.FromPolygons([Vector(v) for v in V],F,all_triangles=False)
    ids=[33,133,159,145,263,362,386,374,1,2,4,5,6,19,94,98,327,61,291,0,17,13,14,152,172,136,150,149,176,148,377,400,378,379,365,397]
    # Nearest observed ray points are targets; do not displace features
    # simply because they are dark in a texture.
    pts=[]
    for i in ids:
        x,z=target[i];hit,_,_,_=tree.ray_cast(Vector((float(x),-3,float(z))),Vector((0,1,0)),6)
        if hit is not None:pts.append(tuple(hit))
    assert len(pts)>=20
    d=cKDTree(pts).query(V)[0];w=np.exp(-.5*(d/.023)**2)*np.clip((V[:,2]-seam)/.045,0,1)
    a=[];b=[]
    for f in F:
        for i,j in enumerate(f):k=f[(i+1)%len(f)];a.extend([j,k]);b.extend([k,j])
    a=np.array(a);b=np.array(b);deg=np.maximum(1,np.bincount(a,minlength=len(V)))[:,None]
    mean=np.zeros_like(V);np.add.at(mean,a,V[b]);mean/=deg
    delta=V-mean;length=np.linalg.norm(delta,axis=1);delta*=np.minimum(1,.00065/np.maximum(length,1e-9))[:,None]
    # Mild feature-local unsharp geometry, no wholesale shrink or feature smoothing.
    out=V+.22*w[:,None]*delta
    inv=head.matrix_world.inverted()
    for v,q in zip(head.data.vertices,out):v.co=inv@Vector(q)
    head.data.update();rec={"head_vertices":len(V),"feature_landmark_hits":len(pts),"max_local_move":float(np.max(np.linalg.norm(out-V,axis=1))),"neck_rim_fixed":True,"visual_approval":False}
    (O/"p392_face_detail.json").write_text(json.dumps(rec,indent=2));return rec
