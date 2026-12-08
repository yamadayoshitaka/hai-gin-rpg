"""P409: image-only, ten-trial facial evidence, dense contours and assembly correction.
Native pixels remain the evidence ceiling. No donor face or hair geometry.
"""
import math,json,time,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

# MediaPipe ordered anatomical loops. Hidden landmarks are priors only.
LOOPS={
"eye_L":[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246],
"eye_R":[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466],
"lip_outer":[61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146],
"lip_inner":[78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95],
"brow_L":[70,63,105,66,107,55,65,52,53,46],
"brow_R":[336,296,334,293,300,276,283,282,295,285],
"nose":[168,6,197,195,5,4,1,2,98,97,2,326,327],
"jaw":[234,93,132,58,172,136,150,149,176,148,152,377,400,378,379,365,397,288,361,323,454],
"iris_L":[469,470,471,472],"iris_R":[474,475,476,477]}
CLOSED={"eye_L","eye_R","lip_outer","lip_inner","brow_L","brow_R","iris_L","iris_R"}
def dense(p,closed=False):
    if closed:p=np.vstack((p,p[:1]))
    t=np.arange((len(p)-1)*10+1)/10
    return np.stack([np.interp(t,np.arange(len(p)),p[:,k]) for k in range(2)],axis=1)
def refine_landmarks(path,native):
    path=Path(path);native=Path(native);audit=path.with_name("p409_"+path.stem+"_dense.json")
    if audit.exists():return
    started=time.monotonic();D=json.loads(path.read_text());stats={};pics=[]
    for name,rec in D.items():
        if not rec.get("detected"):continue
        im=Image.open(native/(name+".png")).convert("RGB")
        rgb=np.asarray(im,dtype=float)/255.;gray=rgb@np.array([.299,.587,.114]);h,w=gray.shape
        p=np.array(rec["points"],float);original=p.copy();sumd=np.zeros_like(p[:,:2]);cnt=np.zeros(len(p));parts={};allcurves={}
        # Ten boundary evidence fields, all mapped back to native coordinates.
        fields=[]
        for sigma in (.35,.45,.55,.65,.8,.95,1.1,1.25,1.4,1.6):
            gy,gx=np.gradient(ndi.gaussian_filter(gray,sigma));fields.append(np.hypot(gx,gy))
        for label,ids in LOOPS.items():
            ids=np.array(ids,int);q=original[ids,:2];closed=label in CLOSED
            # Search normal direction only in a narrow native pixel band.
            d=dense(q,closed);tangent=np.gradient(d,axis=0);norm=np.stack([-tangent[:,1],tangent[:,0]],axis=1)
            norm/=np.maximum(1e-6,np.linalg.norm(norm,axis=1))[:,None]
            offsets=np.linspace(-1.6,1.6,33);X=d[:,None,:]+norm[:,None,:]*offsets[None,:,None]
            trials=[]
            for f in fields:
                g=ndi.map_coordinates(f,[X[:,:,1],X[:,:,0]],order=1,mode="nearest")
                score=g/(np.maximum(g.max(axis=1),.025)[:,None])-.18*(offsets[None,:]/1.6)**2
                ix=np.argmax(score,axis=1);strong=(g.max(axis=1)>.035)
                trials.append(np.where(strong,offsets[ix],0.))
            trials=np.stack(trials);med=np.median(trials,axis=0);spread=np.median(abs(trials-med),axis=0)
            agreement=(spread<=.35)&(np.abs(med)>.12)
            # Limit high confidence edge adjustments and preserve anatomical
            # landmark identity, especially mouth/eye corners.
            delta=ndi.gaussian_filter1d(np.where(agreement,np.clip(med,-1.,1.),0.),1.5)
            fitted=d+norm*delta[:,None];allcurves[label]=fitted.astype(np.float32)
            # In profile views internal far-side landmarks are not measured.
            frontal=not any(x in name for x in ("90","45"))
            if frontal and label not in ("nose","iris_L","iris_R"):
                dd=(fitted-d)[np.arange(len(ids))*10]
                for j,k in enumerate(ids):
                    sumd[k]+=dd[j];cnt[k]+=1
            parts[label]={"dense_samples":len(d),"trials":10,"boundary_consensus_fraction":float(agreement.mean()),"median_shift_native_px":float(np.median(abs(delta))),"visibility":"front inferred landmarks plus native edge evidence" if frontal else "profile/oblique landmarks not independently visibility-certified"}
        p[:,:2]+=sumd/np.maximum(cnt,1)[:,None]
        rec["points"]=p.tolist();rec["p409_precision"]={"original_detector_trials":rec.get("trials"),"native_edge_trials":10,"max_landmark_shift_px":float(np.max(np.linalg.norm(p[:,:2]-original[:,:2],axis=1)))}
        np.savez_compressed(path.parent/("p409_"+path.stem+"_"+name+"_contours.npz"),**allcurves)
        pic=im.resize((w*3,h*3));draw=ImageDraw.Draw(pic)
        for label,q in allcurves.items():draw.line([tuple(v*3) for v in q],fill=(40,230,160),width=1)
        pic.thumbnail((290,300));pics.append((name,pic))
        stats[name]={"parts":parts,"native_size":[w,h],"refinement":rec["p409_precision"]}
    path.with_name(path.stem+"_original.json").write_text(path.read_text())
    path.write_text(json.dumps(D))
    audit.write_text(json.dumps({"method":"ten-scale native edge consensus, 10x contour samples, bounded anatomical landmark fitting","seconds":time.monotonic()-started,"views":stats,"independent_accuracy":None,"ear_internal_and_hidden_depth_not_measured":True},indent=2))
    if pics:
        canvas=Image.new("RGB",(4*300,math.ceil(len(pics)/4)*324),(30,30,33));dr=ImageDraw.Draw(canvas)
        for i,(n,im) in enumerate(pics):
            x=i%4*300;y=i//4*324;canvas.paste(im,(x,y));dr.text((x,y+302),n,fill="white")
        canvas.save(path.parent/("p409_"+path.stem+"_review.jpg"),quality=94)

def precision_prepare(prepare,img,kind):
    # Hair retains its dedicated P407 recognition. Bald silhouette receives
    # ten candidate local edge alignments in native coordinate space.
    q=prepare(img,kind)
    if kind!="bald":return q
    m=q["mask"];rgb=q["rgb"].astype(float)/255.;gray=rgb@np.array([.299,.587,.114])
    sd=ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m)
    trials=[]
    for sigma in (.35,.45,.55,.65,.8,.95,1.1,1.25,1.4,1.6):
        gy,gx=np.gradient(ndi.gaussian_filter(gray,sigma));g=np.hypot(gx,gy)
        # Boundary offsets selected against native contrast, bounded to 1 px.
        best=max(((-.75,0.,.75)),key=lambda t:float(g[(abs(sd-t)<1.25)].mean())-.006*abs(t))
        trials.append(best)
    off=float(np.median(trials));m=(sd>off)
    if not m.any():return q
    yy,xx=np.where(m);top,bottom=int(yy.min()),int(yy.max())
    rows=np.arange(top,bottom+1);l=[];r=[]
    for y in rows:
        xs=np.flatnonzero(m[y]);l.append(xs.min() if len(xs) else np.nan);r.append(xs.max() if len(xs) else np.nan)
    l=np.array(l,float);r=np.array(r,float);valid=np.isfinite(l)&np.isfinite(r)
    if valid.sum()<20:return q
    l=ndi.gaussian_filter1d(np.interp(rows,rows[valid],l[valid]),1.2);r=ndi.gaussian_filter1d(np.interp(rows,rows[valid],r[valid]),1.2)
    y=np.linspace(top,bottom,1024);q.update(mask=m,top=top,bottom=bottom,rows=y,center=np.interp(y,rows,(l+r)/2),radius=np.maximum(1,np.interp(y,rows,(r-l)/2)))
    return q

def repair_assy(meshes,skin,params,phase):
    import bpy
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    W=[skin.matrix_world@v.co for v in skin.data.vertices]
    tree=BVHTree.FromPolygons(W,[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    def coords(ob):return np.array([tuple(v.co) for v in ob.data.vertices])
    def write(ob,p):ob.data.vertices.foreach_set("co",np.asarray(p,np.float32).ravel());ob.data.update()
    def signed(p):
        h,n,_,d=tree.find_nearest(Vector(p))
        return (float((Vector(p)-h).dot(n)),h,n,d) if h is not None else (1.,None,None,1.)
    out={"phase":phase,"parts":{}}
    # Attach ribbon roots to rear bun with a smooth falloff translation.
    bun=next(o for o in meshes if "rear_hair_bun" in o.name);bp=coords(bun);bk=cKDTree(bp)
    for ob in meshes:
        p=coords(ob);t=np.asarray(params[ob]).reshape(-1)
        assert len(t)==len(p),(ob.name,len(t),len(p))
        name=ob.name;connection=None
        if "ribbon" in name:
            root=t<=np.quantile(t,.08);c=p[root].mean(axis=0);dist,j=bk.query(c)
            # attach at the bottom/rear of the bun; taper displacement to
            # preserve visible ribbon ends, rather than translating all.
            anchor=bp[j];delta=anchor-c;w=np.clip(1-(t-t.min())/.55,0,1)**2
            p+=w[:,None]*delta;connection={"before_root_gap":float(dist),"after_root_gap":float(bk.query(p[root].mean(axis=0))[0])}
        elif any(x in name for x in ("sideburn","ear_back","fringe","ear_cover","nape")):
            root=t<=np.quantile(t,.06)
            if root.any():
                c=p[root].mean(axis=0);cl,h,no,dd=signed(c)
                if h is not None and dd>.012 and dd<.15:
                    delta=np.array(h+no*.003)-c;w=np.clip(1-(t-t.min())/.25,0,1)**2
                    p+=w[:,None]*delta;connection={"before_root_gap":float(dd),"after_root_gap":float(signed(p[root].mean(axis=0))[3])}
        # Per-vertex clearance on free hair. Scalp root overlap is intended
        # for growth and anchoring; protect roots, correct visible free ends.
        free=t>.12 if "growth_surface" not in name else np.ones(len(p),bool)
        if "crown" in name or "rear_base" in name:free=t>.18
        ids=np.flatnonzero(free);before=0;after=0;corrections=0
        for _ in range(3):
            d=np.zeros_like(p)
            for j in ids:
                cl,h,n,dist=signed(p[j])
                if h is not None and dist<.10 and cl<.0015:
                    if _==0:before+=int(cl<-.001)
                    d[j]=np.array(n)*min(.035,.0018-cl)
            if not np.any(d):break
            p+=d;corrections+=int(np.count_nonzero(np.linalg.norm(d,axis=1)))
        for j in ids:
            cl,h,n,dist=signed(p[j]);after+=int(dist<.10 and cl<-.001)
        write(ob,p)
        out["parts"][name]={"tested_free_vertices":len(ids),"penetrations_before":before,"penetrations_after":after,"vertex_corrections":corrections,"attachment":connection}
    bpy.context.view_layer.update()
    out["free_vertex_penetration_count"]=sum(x["penetrations_after"] for x in out["parts"].values())
    out["scope"]="static signed nearest-surface proxy, intentional root intersections excluded; not continuous triangle collision proof"
    return out
