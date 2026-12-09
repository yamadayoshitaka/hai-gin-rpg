"""P494 independent source silhouette and mounting regression.
All BVHs are built from actual Blender mesh triangles. Search at reduced
native resolution; final validation uses full source masks. No hair removal.
"""
import numpy as np
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw
from scipy import ndimage as ndi

def build(objects):
    verts=[];faces=[]
    for ob in objects:
        off=len(verts);verts.extend([ob.matrix_world@v.co for v in ob.data.vertices]);faces.extend([tuple(off+i for i in f.vertices) for f in ob.data.polygons])
    assert verts and faces
    return BVHTree.FromPolygons(verts,faces)

def mat_for(scale,delta,center):
    m=Matrix.Diagonal((*map(float,scale),1.))
    m.translation=Vector(center+delta-scale*center)
    return m

def rays_for(views,ray,step=6):
    data={}
    for n,v in views.items():
        h,w=v["m"].shape;ys,xs=np.mgrid[0:h:step,0:w:step]
        origins=[];dirs=[]
        for x,y in zip(xs.ravel(),ys.ravel()):
            p,d=ray(v,(int(x),int(y)));origins.append(tuple(p));dirs.append(tuple(d))
        data[n]=(np.array(origins),np.array(dirs),ys.shape,v["m"][::step,::step],v["acc"][::step,::step])
    return data

def mask_cast(tree,data,scale,delta,center,H):
    out={}
    for n,(o,d,shape,_,__) in data.items():
        a=(o-center-delta)/scale+center;b=d/scale
        b/=np.maximum(1e-9,np.linalg.norm(b,axis=1,keepdims=True))
        out[n]=np.fromiter((tree.ray_cast(Vector(p),Vector(q),5*H)[0] is not None for p,q in zip(a,b)),bool,len(a)).reshape(shape)
    return out

def iou(a,b):
    u=(a|b).sum()
    return float((a&b).sum()/u) if u else 1.

def score(pred,data,access=False):
    vals=[iou(pred[n],v[4 if access else 3]) for n,v in data.items() if (not access or v[4].any())]
    return float(np.mean(vals))

def union(caches,data):
    return {n:np.logical_or.reduce([c[n] for c in caches]) for n in data}

def optimize(hair,access,views,ray,H,C,GC,O,A):
    # Source-only objective. Each accepted proposal must improve the
    # actual sampled silhouettes. Keep part transforms bounded so
    # the attachment does not drift without limit.
    data=rays_for(views,ray,6)
    groups={}
    for ob in hair:
        r=ob["groom_region"]
        if r in ("front","tendril"):r="front"
        elif r in ("side","side_overlay"):r="side"
        elif r in ("rear","rear_base"):r="rear_base"
        groups.setdefault(r,[]).append(ob)
    # Treat tied bun/ribbon as one local attachment in hair search;
    # ribbon has its own source fit afterward.
    states={};cache={}
    for k,obs in groups.items():
        pts=np.array([tuple(ob.matrix_world@v.co) for ob in obs for v in (ob.data.vertices[i] for i in range(0,len(ob.data.vertices),max(1,len(ob.data.vertices)//60)))])
        center=np.mean(pts,axis=0)
        tree=build(obs)
        sc=np.ones(3);de=np.zeros(3)
        states[k]=(tree,center,sc,de)
        cache[k]=mask_cast(tree,data,sc,de,center,H)
    before=union(list(cache.values()),data);base=score(before,data)
    log=[]
    for round0 in range(2):
        for k,obs in groups.items():
            tree,center,sc,de=states[k];best=score(union(list(cache.values()),data),data)
            best0=best;winner=(sc,de,cache[k])
            # Coarse-to-fine, bounded moves and shape variations.
            ds=(.026 if round0==0 else .012)*H
            ss=.10 if round0==0 else .05
            proposals=[]
            for ax in range(3):
                for sign in (-1,1):
                    d=de.copy();d[ax]+=sign*ds
                    proposals.append((sc.copy(),d))
                    s=sc.copy();s[ax]+=sign*ss
                    proposals.append((s,de.copy()))
            other=union([v for key,v in cache.items() if key!=k],data) if len(cache)>1 else {n:np.zeros(v[2],bool) for n,v in data.items()}
            for s,d in proposals:
                if np.max(abs(d))>.045*H or np.min(s)<.83 or np.max(s)>1.20:continue
                pred=mask_cast(tree,data,s,d,center,H)
                comb={n:other[n]|pred[n] for n in data}
                val=score(comb,data)
                if val>best+1e-5:best=val;winner=(s,d,pred)
            sc,de,cache[k]=winner;states[k]=(tree,center,sc,de)
            log.append({"round":round0,"part":k,"before":best0,"after":best,"scale":sc.tolist(),"delta":de.tolist()})
    for k,obs in groups.items():
        _,center,sc,de=states[k];m=mat_for(sc,de,center)
        for ob in obs:ob.matrix_world=m@ob.matrix_world
    # Tie initial ribbon location to bun movement; then refine accessory
    # silhouette with its own objective, without using head visibility.
    if "bun" in states:
        _,center,sc,de=states["bun"];m=mat_for(sc,de,center)
        for ob in access:ob.matrix_world=m@ob.matrix_world
    import bpy
    bpy.context.view_layer.update()
    atr=build(access);center=np.mean([tuple(ob.matrix_world@v.co) for ob in access for v in (ob.data.vertices[i] for i in range(0,len(ob.data.vertices),max(1,len(ob.data.vertices)//70)))],axis=0)
    sc=np.ones(3);de=np.zeros(3);ap=mask_cast(atr,data,sc,de,center,H);ab=score(ap,data,True);best=ab
    for step in (.045,.020):
        for ax in range(3):
            win=(sc,de,ap)
            for sign in (-1,1):
                for mode in ("move","scale"):
                    s=sc.copy();d=de.copy()
                    if mode=="move":d[ax]+=sign*step*H
                    else:s[ax]+=sign*step*3
                    if np.max(abs(d))>.06*H or np.min(s)<.75 or np.max(s)>1.28:continue
                    p=mask_cast(atr,data,s,d,center,H);val=score(p,data,True)
                    if val>best+1e-5:best=val;win=(s,d,p)
            sc,de,ap=win
    m=mat_for(sc,de,center)
    for ob in access:ob.matrix_world=m@ob.matrix_world
    bpy.context.view_layer.update()
    after=union(list(cache.values()),data)
    A["hair_only_regression"]={"objective":"mean native-mask sampled IoU, hair only; no head visibility","sampling_step_px":6,"before":base,"after":score(after,data),"iterations":log,"per_view_before":{n:iou(before[n],data[n][3]) for n in data},"per_view_after":{n:iou(after[n],data[n][3]) for n in data}}
    A["ribbon_only_regression"]={"before":ab,"after":best,"scale":sc.tolist(),"delta":de.tolist(),"head_excluded":True}
    for n in data:
        target=data[n][3];p=before[n];q=after[n]
        def panel(p):
            im=np.zeros((*p.shape,3),np.uint8)+35;im[target&p]=[190,190,190];im[target&~p]=[230,65,60];im[p&~target]=[60,140,230];return Image.fromarray(im).resize((p.shape[1]*6,p.shape[0]*6),Image.Resampling.NEAREST)
        l=panel(p);r=panel(q);im=Image.new("RGB",(l.width*2,l.height+22),(35,35,35));im.paste(l,(0,22));im.paste(r,(l.width,22));dr=ImageDraw.Draw(im);dr.text((4,3),"BEFORE",fill="white");dr.text((l.width+4,3),"AFTER",fill="white");im.save(O/(n+"_regression_before_after.jpg"),quality=94)
    print("P494_HAIR_ONLY_REGRESSION",base,A["hair_only_regression"]["after"],"ribbon",ab,best,flush=True)

def mount(hair,access,head,views,project,sample,GC,H,A,O):
    # Separate assembly regression. Use only scalp points supported by
    # a visible source hair mask; never penalize intentional face opening.
    import bpy
    tr=build(hair);p=np.asarray(head)[::max(1,len(head)//18000)]
    d=p-GC;norm=np.linalg.norm(d,axis=1);d/=np.maximum(norm[:,None],1e-9)
    visible=np.zeros(len(p));support=np.zeros(len(p))
    for n,v in views.items():
        if n=="bottom":continue
        weight=np.clip((d@v["d"]-.40)/.60,0,1)
        ok=sample(v["sdf"],project(v,p))>3
        visible+=weight;support+=weight*ok
    keep=(visible>.3)&(support/np.maximum(visible,1e-8)>.72)&(p[:,2]>GC[2]-.22*H)
    # Actual skin surface probes, only where source says hair should be.
    p=p[keep];d=d[keep];assert len(p)>50,"not enough scalp mount probes"
    if len(p)>2500:
        idx=np.linspace(0,len(p)-1,2500).astype(int);p=p[idx];d=d[idx]
    def evaluate(s,delta):
        gaps=[]
        for pt,n in zip(p,d):
            a=pt+n*.22*H
            origin=(a-GC-delta)/s+GC
            hit,_,_,dist=tr.ray_cast(Vector(origin),Vector(-n),.25*H/s)
            gaps.append(np.nan if hit is None else .22*H-dist*s)
        g=np.array(gaps);valid=np.isfinite(g);covered=valid&(g>=-.003*H);floating=valid&(g>.095*H)
        exposed=~covered
        result={"probes":len(g),"uncovered_fraction":float(exposed.mean()),"excessive_gap_fraction":float(floating.mean()),"inside_skin_or_missing_fraction":float(exposed.mean()),"median_gap":float(np.median(g[valid])) if valid.any() else None}
        return result,float(exposed.mean()+.55*floating.mean())
    initial,best=evaluate(1.,np.zeros(3));win=(1.,np.zeros(3),initial)
    for s in (1.,1.008,1.016,1.025):
        for z in (-.006,0,.006):
            delta=np.array([0.,0.,z*H]);r,val=evaluate(s,delta)
            # Keep global shape unchanged except very small rigid/scale
            # mounting correction. No deletion or local hair clipping.
            val+=.15*abs(s-1)+.1*abs(z)
            if val<best-1e-6:best=val;win=(s,delta,r)
    s,delta,result=win;m=mat_for(np.full(3,s),delta,GC)
    counts=[(o.name,len(o.data.vertices),len(o.data.polygons)) for o in hair+access]
    for ob in hair+access:ob.matrix_world=m@ob.matrix_world
    bpy.context.view_layer.update()
    assert counts==[(o.name,len(o.data.vertices),len(o.data.polygons)) for o in hair+access]
    A["mount_regression"]={"objective":"source-supported scalp coverage and gap only; no assembled IoU","before":initial,"after":result,"scale":s,"translation":delta.tolist(),"hair_topology_preserved":True,"head_geometry_unchanged":True,"limitation":"radial coverage probes, not exhaustive penetration detection or true anatomical scalp segmentation"}
    print("P494_MOUNT_REGRESSION",A["mount_regression"],flush=True)
