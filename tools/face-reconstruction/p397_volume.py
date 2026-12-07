"""P397 full portrait source / swept strand mesh. No independent hair images."""
import bpy,bmesh,math,os,json
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path("work/p397_ai")
def bbox(m):
    y,x=np.nonzero(m);return int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)
def register(views,headV,O,montage,D):
    out=[];audit={};pics=[]
    for n,v in views.items():
        im=Image.open(ROOT/(n+"_ai4x.png")).convert("RGB")
        m=np.asarray(Image.open(ROOT/(n+"_union.png")).convert("L"))>127
        assert m.any()
        # Native source face landmarks align identical facial features rather
        # than fitting crown height to a separately framed hair-only crop.
        d=D.get("hair_"+n,{});b=D.get("bald_"+n,{})
        if d.get("detected") and b.get("detected"):
            ids=[1,2,4,5,6,19,33,133,263,362,61,291,152,168]
            p=np.array(d["points"])[ids,:2]*4;q=np.array(b["points"])[ids,:2]
            pp=p-p.mean(axis=0);qq=q-q.mean(axis=0)
            scale=float(np.sum(pp*qq)/max(1,np.sum(pp*pp)))
            scale=float(np.clip(scale,.08,.60));off=q.mean(axis=0)-scale*p.mean(axis=0)
            method="matching face landmarks"
        else:
            crown=np.asarray(Image.open(ROOT/(n+"_crown.png")).convert("L"))>127
            x,y,X,Y=bbox(crown);scale=float(np.median(v["q"]["radius"][145:300])*2*1.10/max(1,X-x))
            off=np.array([v["cx"]-(x+X)/2*scale,v["q"]["top"]-.035*v["h"]-y*scale]);method="estimated crown alignment"
        out.append({"name":n,"angle":v["a"],"rgb":np.asarray(im),"mask":m,"clean_mask":m,"scale":scale,"offset":off})
        audit[n]={"scale":scale,"offset":off.tolist(),"method":method}
        pics.append((im,n+" full portrait"))
    assert all(n in audit for n in ("front","left90","right90","back"))
    (O/"p397_registration.json").write_text(json.dumps(audit,indent=2));montage(pics,"p397_original_views.jpg")
    return out
def build(headV,headF,skin,hairdata,views,mesh,material,O,montage,lm3):
    data={d["name"]:d for d in hairdata}
    parts=[];movable={};records={};guide_images=[]
    tree=BVHTree.FromPolygons([skin.matrix_world@v.co for v in skin.data.vertices],[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    scalp=BVHTree.FromPolygons([Vector(v) for v in headV],headF,all_triangles=False)
    ztop=float(headV[:,2].max());center=np.median(headV[(headV[:,2]>.64)&(headV[:,2]<.94)],axis=0)
    eye=float(np.mean(lm3[[33,133,263,362],2]));chin=float(lm3[152,2]);forehead=float(lm3[10,2])
    pal=[]
    for n in data:
        im=data[n]["rgb"];m=np.asarray(Image.open(ROOT/(n+"_crown.png")).convert("L"))>127
        pal.extend(im[m][::max(1,int(m.sum()/2000))].tolist())
    pal=np.asarray(pal,float);assert len(pal)>20
    med=np.median(pal,axis=0);lo,hi=np.quantile(pal.mean(axis=1),[.15,.85])
    # Neutral source-derived base color and fine longitudinal fiber UV.
    # No projected broad baked shadow or independent texture image.
    size=1024;u=np.arange(size,dtype=float)[None,:]/size;t=np.arange(size,dtype=float)[:,None]/size
    fiber=4*np.sin(2*np.pi*(98*u+.12*np.sin(7*t)))+2*np.sin(2*np.pi*(181*u+.1*np.cos(5*t)))
    tex=np.uint8(np.clip(med[None,None,:]+fiber[:,:,None],0,255))
    texpath=O/"p397_fiber.png";Image.fromarray(tex).save(texpath)
    mat=material("P397 source sampled hair fibers",tuple((med/255).tolist()))
    bs=mat.node_tree.nodes.get("Principled BSDF");tx=mat.node_tree.nodes.new("ShaderNodeTexImage");tx.image=bpy.data.images.load(str(texpath.resolve()));tx.image.pack()
    mat.node_tree.links.new(tx.outputs["Color"],bs.inputs["Base Color"]);bs.inputs["Roughness"].default_value=.48
    if "Anisotropic IOR Level" in bs.inputs:bs.inputs["Anisotropic IOR Level"].default_value=.55
    elif "Anisotropic" in bs.inputs:bs.inputs["Anisotropic"].default_value=.55
    def axis_for(n):
        a=math.radians(data[n]["angle"]);return np.array([math.cos(a),math.sin(a),0.]),np.array([math.sin(a),-math.cos(a),0.])
    def coord(n,x,y):
        d=data[n];v=views[n]
        return (x*d["scale"]+d["offset"][0]-v["cx"])/v["h"],1-(y*d["scale"]+d["offset"][1]-v["q"]["top"])/v["h"]
    def ray(axis,dir,u,z,tree0=scalp):
        p=axis*u+dir*2+np.array([0,0,z]);hit,n,_,_=tree0.ray_cast(Vector(p),Vector(-dir),4)
        return np.array(hit) if hit is not None else None
    def scalp_point(theta,z):
        d=np.array([math.cos(theta),math.sin(theta),0.]);p=np.array([center[0],center[1],z])+d*2
        hit,n,_,_=scalp.ray_cast(Vector(p),Vector(-d),4)
        return np.array(hit)+d*.006 if hit is not None else np.array([center[0],center[1],z])+d*.03
    def clear(P,r):
        # Local clearance at guide samples, not pointwise deformation of a plate.
        P=P.copy()
        for j,p in enumerate(P):
            hit,n,_,_=tree.find_nearest(Vector(p))
            if hit is None:continue
            n=np.array(n);dist=float((p-np.array(hit))@n)
            if dist<r[j]+.001 and dist>-.12:P[j]+=n*(r[j]+.001-dist)
        return P
    def smoothpath(points,steps=38):
        p=np.asarray(points,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        good=np.r_[True,np.diff(d)>1e-6];p=p[good];d=d[good];assert len(d)>=2
        t=d/d[-1];tt=np.linspace(0,1,steps);return CubicSpline(t,p,axis=0,bc_type="natural")(tt)
    def add(name,guides,mat0=mat,move=False):
        V=[];F=[];UV=[];stats=[];radial=8
        for path,radius in guides:
            P=smoothpath(path);t=np.linspace(0,1,len(P))
            rr=np.maximum(.00045,float(radius)*(.52+.48*np.sin(np.pi*np.clip(t/.92,0,1))**.45)*(1-.90*t**6))
            P=clear(P,rr);prev=None;off=len(V)
            for i,(p,r) in enumerate(zip(P,rr)):
                tan=P[min(i+1,len(P)-1)]-P[max(i-1,0)];tan/=max(1e-8,np.linalg.norm(tan))
                if prev is None:
                    q=np.array([0.,0.,1.]) if abs(tan[2])<.9 else np.array([1.,0.,0.]);q=q-tan*(q@tan)
                else:q=prev-tan*(prev@tan)
                q/=max(1e-8,np.linalg.norm(q));prev=q;z=np.cross(tan,q)
                for k in range(radial):
                    ang=2*np.pi*k/radial
                    V.append(p+r*(q*np.cos(ang)+z*np.sin(ang)*.78));UV.append((k/radial,t[i]))
                if i:
                    for k in range(radial):
                        l=(k+1)%radial;f=off+(i-1)*radial+k;g=off+(i-1)*radial+l
                        F.append((f,g,g+radial,f+radial))
            F.extend([tuple(off+k for k in range(radial-1,-1,-1)),tuple(off+(len(P)-1)*radial+k for k in range(radial))])
            stats.append({"centerline_length":float(np.linalg.norm(np.diff(P,axis=0),axis=1).sum()),"radius":float(radius),"root":P[0].tolist(),"tip":P[-1].tolist()})
        assert V and F,name
        ob=mesh("Character_hair_"+name,np.asarray(V),F,mat0)
        bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
        for p in ob.data.polygons:p.use_smooth=True
        uv=ob.data.uv_layers.new(name="Longitudinal strand UV")
        for p in ob.data.polygons:
            ids=[ob.data.loops[i].vertex_index for i in p.loop_indices];u=[UV[j][0] for j in ids];seam=max(u)-min(u)>.5
            for i,j in zip(p.loop_indices,ids):
                x,y=UV[j];uv.data[i].uv=(x+1 if seam and x<.5 else x,y)
        parts.append(ob);movable[ob.name]=move
        ob["target_length"]=float(np.ptp(np.array(V)[:,2]))
        records[name]={"method":"cubic spline swept elliptical cross sections","guide_count":len(guides),"guide_measurements":stats,"vertices":len(V),"faces":len(F),"hidden_depth_inferred":True}
        return ob
    # Layered crown bundles root along the actual forehead/ear/nape surface.
    # Sweep from the parting/crown to the posterior gathered hair, NOT a shell.
    for side,sign in (("left",-1),("right",1)):
        guides=[]
        for j in range(32):
            f=(j+.5)/32;theta=-math.pi/2+sign*(.10+2.75*f)
            lower=forehead-.025 if f<.30 else eye+.09-(.13*max(0,f-.65)/.35)
            lower=float(np.clip(lower,chin+.15,ztop-.10))
            root=scalp_point(theta,lower);mid=scalp_point(theta+sign*.25,ztop-.11-.13*f)
            high=scalp_point(theta+sign*.50,ztop-.035-.11*f)
            rear=scalp_point(math.pi/2+sign*(.70-.60*f),max(chin+.21,ztop-.32-.06*f))
            # root-to-bun curves with high point first near the part.
            path=[root,mid,high,(high+rear)/2+np.array([0,.025,.025]),rear]
            guides.append((path,.012+.006*np.sin(np.pi*f)))
        add("crown_"+side,guides)
    # Visible masks determine each guide's native projected endpoints and
    # variable width. Follow a continuous interval through the SAM mask.
    def mask_guides(n,label,count,mode):
        m=np.asarray(Image.open(ROOT/(n+"_"+label+".png")).convert("L"))>127
        x,y,X,Y=bbox(m);axis,d=axis_for(n);rowlist=[]
        for row in np.linspace(y,Y-1,30):
            ix=np.flatnonzero(m[int(round(row))])
            if len(ix)>2:rowlist.append((row,ix))
        assert len(rowlist)>=4,(n,label)
        guides=[]
        for j in range(count):
            f=(j+.5)/count;pts=[];widths=[]
            for row,ix in rowlist:
                xx=float(np.quantile(ix,f));u,z=coord(n,xx,row);pts.append((u,z));widths.append(float(np.ptp(ix))*data[n]["scale"]/views[n]["h"])
            p=np.array(pts);r=float(np.clip(np.median(widths)/(count*1.65),.0025,.012))
            path=[];last=None
            for k,(u,z) in enumerate(p):
                hit=ray(axis,d,u,z,tree);q=k/max(1,len(p)-1)
                if hit is not None and (q<.3 or mode=="fringe"):
                    depth=float(hit@d)+r+.004
                elif last is not None:
                    depth=last+.0015*math.sin(math.pi*q)
                    if hit is not None:depth=max(depth,float(hit@d)+r+.002)
                else:depth=float(center@d)+.12
                last=depth;path.append(axis*u+d*depth+np.array([0,0,z]))
            guides.append((path,r))
        return guides
    add("fringe_left",mask_guides("front","fringe_left",18,"fringe"),move=True)
    add("fringe_right",mask_guides("front","fringe_right",18,"fringe"),move=True)
    add("sideburn_left",mask_guides("front","sideburn_left",11,"loose"),move=True)
    add("sideburn_right",mask_guides("front","sideburn_right",11,"loose"),move=True)
    # Side/back source sets bun extent; interleaved three-strand braids
    # follow true 3D helical crossovers along the curved scalp.
    bm=np.asarray(Image.open(ROOT/"back_bun.png").convert("L"))>127;x,y,X,Y=bbox(bm)
    l,zt=coord("back",x,y);r,zb=coord("back",X,Y);bc=np.array([-(l+r)/2,center[1],(zt+zb)/2])
    hit=ray(np.array([1.,0,0]),np.array([0,1.,0]),bc[0],bc[2],scalp)
    bc[1]=(float(hit[1]) if hit is not None else float(center[1])+.14)+.035
    bw=float(np.clip(abs(r-l)*.5,.04,.15));bh=float(np.clip(abs(zt-zb)*.5,.035,.12))
    for side,sgn in (("left",-1),("right",1)):
        # Determine observed side braid vertical endpoints; use true
        # 3D centerline on scalp, not an image-plane emboss.
        n="left90" if sgn<0 else "right90";m=np.asarray(Image.open(ROOT/(n+"_braid.png")).convert("L"))>127
        x,y,X,Y=bbox(m);_,bt=coord(n,x,y);_,bb=coord(n,X,Y)
        zhi=float(np.clip(bt,ztop-.23,ztop-.05));zlo=float(np.clip(bb,chin+.14,zhi-.02))
        paths=[]
        for k in range(3):
            path=[]
            for j,t in enumerate(np.linspace(0,1,40)):
                theta=-math.pi/2+sgn*(.70+2.35*t)
                p=scalp_point(theta,zhi+(zlo-zhi)*t);q=2*math.pi*(5.0*t+k/3)
                dr=np.array([math.cos(theta),math.sin(theta),0.])
                p=p+dr*(.025+.010*math.cos(q))+np.array([0,0,.015*math.sin(q)])
                p=p*(1-t**5)+(bc+np.array([sgn*bw*.5,0,0]))*t**5;path.append(p)
            paths.append((path,.012))
        add("braid_"+side,paths)
    paths=[]
    for j in range(26):
        f=j/26;pts=[]
        for t in np.linspace(0,1,45):
            ang=2*np.pi*(f+t*.85);rad=.92-.65*t
            pts.append(bc+np.array([bw*rad*np.cos(ang),.022+.035*np.sin(np.pi*t),bh*rad*np.sin(ang)]))
        paths.append((pts,.012))
    add("rear_hair_bun",paths)
    # Ribbon from blue pixels in original back portrait. Bow loops and two
    # tapered tails are independent geometry, with no extra image.
    ribbon=material("P397 original navy ribbon",(.035,.055,.12))
    rm=np.asarray(Image.open(ROOT/"back_ribbon.png").convert("L"))>127
    x,y,X,Y=bbox(rm);l,zt=coord("back",x,y);r,zb=coord("back",X,Y)
    rc=np.array([-(l+r)/2,bc[1]+.048,zt]);rw=float(np.clip(abs(r-l)/2,.025,.09))
    guides=[]
    for s in (-1,1):
        guides.append(([rc,rc+np.array([s*rw,.008,-.012]),rc+np.array([s*rw,.015,-.04]),rc+np.array([0,.008,-.025])],.012))
        guides.append(([rc,rc+np.array([s*rw*.55,.012,-.05]),np.array([rc[0]+s*rw*.7,rc[1]+.01,zb])],.009))
    add("ribbon",guides,ribbon,True)
    # Keep actual measured source masks and inferred guide geometry separate.
    (O/"p394_scalp_surface.json").write_text(json.dumps({"method":"ray attachment to fitted scalp","root_guide_groups":2,"head_top":ztop,"no_independent_hair_source":True},indent=2))
    (O/"p394_surface_parts.json").write_text(json.dumps(records,indent=2))
    return parts,movable,records
def fit_face(head,neck,target,seam,O):
    # Actual geometry repair, not just texture shading. Smooth high
    # frequency bumps while anchoring detected feature curves and the rim.
    V=np.array([tuple(head.matrix_world@v.co) for v in head.data.vertices]);F=[tuple(p.vertices) for p in head.data.polygons]
    tree=BVHTree.FromPolygons([Vector(x) for x in V],F,all_triangles=False)
    groups={"eyes":[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246,263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466],"nose":[1,2,4,5,6,19,94,97,98,327,326,168,195,197],"lips":[61,185,40,39,37,0,267,269,270,409,291,308,415,310,311,312,13,14,78,17,84,91],"jaw":[152,172,136,150,149,176,148,377,400,378,379,365,397]}
    pts={};allp=[]
    for n,ids in groups.items():
        hits=[]
        for i in ids:
            x,z=target[i];p,_,_,_=tree.ray_cast(Vector((float(x),-3,float(z))),Vector((0,1,0)),6)
            if p is not None:hits.append(tuple(p))
        assert hits,n;pts[n]=np.asarray(hits);allp.extend(hits)
    aa=[];bb=[]
    for f in F:
        for i,j in enumerate(f):k=f[(i+1)%len(f)];aa.extend([j,k]);bb.extend([k,j])
    a=np.array(aa);b=np.array(bb);degree=np.maximum(1,np.bincount(a,minlength=len(V)))[:,None]
    def avg(x):
        mean=np.zeros_like(x);np.add.at(mean,a,x[b]);return mean/degree
    d=cKDTree(allp).query(V)[0]
    # Keep anatomical feature curves and seam fixed; allow surrounding
    # cheek/jaw/forehead/temple/neck transition to relax without shrink.
    protect=np.exp(-.5*(d/.008)**2);w=(1-protect)*np.clip((V[:,2]-seam)/.045,0,1)
    w*=np.where(V[:,1]<.12,1.,.65)
    initial=np.linalg.norm(V-avg(V),axis=1);out=V.copy()
    for _ in range(14):
        for lam in (.42,-.43):
            diff=avg(out)-out;mag=np.linalg.norm(diff,axis=1);diff*=np.minimum(1,.0015/np.maximum(mag,1e-9))[:,None]
            out+=lam*w[:,None]*diff
        shift=out-V;length=np.linalg.norm(shift,axis=1);out=V+shift*np.minimum(1,.006/np.maximum(length,1e-9))[:,None]
    final=np.linalg.norm(out-avg(out),axis=1)
    region=w>.6;accepted=bool(region.any() and np.median(final[region])<=np.median(initial[region]))
    if not accepted:out=V.copy()
    # Fit the lower frontal outline to the native jaw landmark curve.
    # Narrow only where the source is narrower; preserve chin height,
    # mouth and seam. Never impose a universal V-shaped jaw.
    jc=target[152];jawids=([148,176,149,150,136,172],[377,400,378,379,365,397])
    jaw_before=[];jaw_after=[];baseout=out.copy()
    for ids in jawids:
        raw=target[[152]+list(ids)];side=1 if np.median(raw[1:,0])>jc[0] else -1
        order=np.argsort(raw[:,1]);z0=raw[order,1];width=np.abs(raw[order,0]-jc[0])
        zlo=float(jc[1]+.018);zhi=float(min(z0.max()-.008,jc[1]+.16))
        if zhi<=zlo:continue
        zs=np.linspace(zlo,zhi,97);want=np.interp(zs,z0,width)
        def widths(arr):
            ret=[]
            for z in zs:
                sel=(abs(arr[:,2]-z)<.012)&(arr[:,1]<.015)&(side*(arr[:,0]-jc[0])>0)
                ret.append(float(np.quantile(side*(arr[sel,0]-jc[0]),.98)) if sel.sum()>3 else np.nan)
            ret=np.array(ret);valid=np.isfinite(ret)
            if valid.sum()<5:return None
            return np.interp(zs,zs[valid],ret[valid])
        got=widths(out)
        if got is None:continue
        dz=out[:,2];dx=side*(out[:,0]-jc[0])
        ratio=np.clip(want/np.maximum(got,.015),.85,1.03)
        band=np.clip((dz-jc[1])/.025,0,1)*np.clip((zhi+.025-dz)/.045,0,1)*np.clip((dz-seam)/.045,0,1)
        lateral=np.clip((dx-.025)/.045,0,1);anterior=np.clip((.055-out[:,1])/.065,0,1)
        cand=out.copy();cand[:,0]=out[:,0]+side*dx*(np.interp(dz,zs,ratio)-1)*band*lateral*anterior
        g1=widths(cand);e0=float(np.mean(abs(got-want)));e1=float(np.mean(abs(g1-want))) if g1 is not None else e0+1
        jaw_before.append(e0);jaw_after.append(min(e0,e1))
        if e1<e0:out=cand
    # Remove high-frequency chin-underjaw and neck folds while anchoring
    # the lip landmarks, head/neck shared rim and planar bottom.
    chinzone=np.exp(-.5*((out[:,2]-jc[1]+.018)/.052)**2)*np.clip((out[:,2]-seam)/.04,0,1)
    chinzone*=1-np.exp(-.5*(d/.010)**2)
    for _ in range(8):
        for lam in (.42,-.43):
            diff=avg(out)-out;mag=np.linalg.norm(diff,axis=1)
            out+=lam*chinzone[:,None]*diff*np.minimum(1,.002/np.maximum(mag,1e-9))[:,None]
    nv=np.array([tuple(neck.matrix_world@v.co) for v in neck.data.vertices]);ne=set()
    for p in neck.data.polygons:
        f=list(p.vertices)
        for a0,b0 in zip(f,f[1:]+f[:1]):ne.add((a0,b0));ne.add((b0,a0))
    ni,nj=np.array(sorted(ne)).T;nd=np.maximum(1,np.bincount(ni,minlength=len(nv)))[:,None]
    nw=np.clip((seam-nv[:,2])/.035,0,1)*np.clip(nv[:,2]/.025,0,1);nn=nv.copy()
    for _ in range(12):
        for lam in (.45,-.46):
            av=np.zeros_like(nn);np.add.at(av,ni,nn[nj]);df=av/nd-nn;mag=np.linalg.norm(df,axis=1)
            nn+=lam*nw[:,None]*df*np.minimum(1,.002/np.maximum(mag,1e-9))[:,None]
    # The existing cap is not reconstructed here; hold the cut plane.
    nn[nv[:,2]<.002,2]=nv[nv[:,2]<.002,2]
    invn=neck.matrix_world.inverted()
    for v,p in zip(neck.data.vertices,nn):v.co=invn@Vector(p)
    neck.data.update()
    final=np.linalg.norm(out-avg(out),axis=1)
    inv=head.matrix_world.inverted()
    for v,q in zip(head.data.vertices,out):v.co=inv@Vector(q)
    head.data.update()
    rec={"method":"feature anchored nonshrinking Taubin mesh smoothing","accepted":accepted,"vertices":len(V),"before_median_laplacian":float(np.median(initial[region])) if region.any() else None,"after_median_laplacian":float(np.median(final[region])) if region.any() else None,"max_displacement":float(np.max(np.linalg.norm(out-V,axis=1))),"feature_hits":{k:len(p) for k,p in pts.items()},"visual_verified":False,"jaw_native_curve_error_before":jaw_before,"jaw_native_curve_error_after":jaw_after,"neck_smoothed_vertices":int((nw>0).sum()),"neck_shared_rim_fixed":True}
    (O/"p393_mesh_correction.json").write_text(json.dumps(rec,indent=2));return rec
def regression(parts,hairdata,views,scene,render,material,montage,O):
    # Actual multi-view Blender renders, image-overlap residuals, geometry
    # correction trials and rollback. No acceptance from a proxy alone.
    prev={o:o.hide_render for o in scene.objects if o.type=="MESH"};mats={o:list(o.data.materials) for o in parts}
    world=tuple(scene.world.color);white=material("P393 mask white",(1,1,1));black=material("P393 mask black",(0,0,0))
    items=[];scores={};expected={};affines={};original={}
    for hd in hairdata:
        n=hd["name"];v=views[n];k=1.24*v["h"]/512;sc=hd["scale"];off=hd["offset"]
        af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-off[1])/sc)
        affines[n]=af
        expected[n]=np.asarray(Image.fromarray(hd["clean_mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
    def measure(tag):
        masks={};scs={}
        for hd in hairdata:
            n=hd["name"]
            got=np.asarray(render("p393_hair_mask_"+tag+"_"+n+".png",hd["angle"],kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
            masks[n]=got;ref=expected[n];scs[n]=float((got&ref).sum()/max(1,(got|ref).sum()))
        return masks,scs
    def diagnostic(mask,ref):
        rgb=np.zeros((512,512,3),np.uint8);rgb[mask&ref]=[70,220,145];rgb[ref&~mask]=[255,70,70];rgb[mask&~ref]=[70,155,255]
        return Image.fromarray(rgb)
    movable=[o for o in parts if any(k in o.name for k in ("fringe","sideburn","side_lock","rear_hair"))]
    skin=bpy.data.objects.get("Character_skin_continuous")
    assert skin is not None
    tree=BVHTree.FromPolygons([skin.matrix_world@v.co for v in skin.data.vertices],[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    def penetrations(o,arr):
        count=0
        for p in arr[::max(1,len(arr)//1500)]:
            hit,n,_,_=tree.find_nearest(Vector(p))
            if hit is not None and (Vector(p)-hit).dot(n)<-.001:count+=1
        return count
    def setv(o,V):
        for v,p in zip(o.data.vertices,V):v.co=Vector(p)
        o.data.update()
    trials=[]
    try:
        for o in prev:o.hide_render=o not in parts
        for o in parts:
            for i in range(len(o.data.materials)):o.data.materials[i]=black if o.name.endswith("_ribbon") else white
        scene.world.color=(0,0,0)
        masks,scores=measure("before");initial=dict(scores);initial_masks=dict(masks)
        for attempt in range(2):
            backup={o:np.array([tuple(v.co) for v in o.data.vertices]) for o in movable}
            changed=0
            for o,V in backup.items():
                delta=np.zeros_like(V);weights=np.zeros(len(V))
                for hd in hairdata:
                    n=hd["name"];ref=expected[n];got=masks[n]
                    if not ref.any() or not got.any():continue
                    a=math.radians(hd["angle"]);axis=np.array([math.cos(a),math.sin(a),0.])
                    px=256+(V@axis)*512/1.24;py=256+(.5-V[:,2])*512/1.24
                    # Signed distance to source boundary; only move visible
                    # silhouette-near excess vertices, never internal roots.
                    sd=ndi.distance_transform_edt(~ref)-ndi.distance_transform_edt(ref)
                    gy,gx=np.gradient(ndi.gaussian_filter(sd,1.1));coords=[py,px]
                    err=ndi.map_coordinates(sd,coords,order=1,mode="nearest")
                    edge=ndi.distance_transform_edt(got)-ndi.distance_transform_edt(~got)
                    on=abs(ndi.map_coordinates(edge,coords,order=1,mode="nearest"))<3.5
                    w=on&(err>1.2)&(err<36)&(px>=1)&(px<511)&(py>=1)&(py<511)
                    dx=ndi.map_coordinates(gx,coords,order=1,mode="nearest");dy=ndi.map_coordinates(gy,coords,order=1,mode="nearest")
                    step=np.minimum(err,4.)*512**-1*1.24*.65
                    delta+=(-dx[:,None]*axis+dy[:,None]*np.array([0,0,1.]))*(step*w)[:,None];weights+=w
                z=V[:,2];root=np.clip((z.max()-z)/max(.001,np.ptp(z))/.25,0,1)
                root=np.clip((root-.35)/.65,0,1)
                move=delta/np.maximum(1,weights)[:,None]*root[:,None]
                # Smooth the correction field itself so render feedback
                # cannot create new serrated silhouettes.
                ee=np.array([tuple(e.vertices) for e in o.data.edges],dtype=int)
                ii,jj=np.concatenate((ee,ee[:,::-1]),axis=0).T
                deg=np.maximum(1,np.bincount(ii,minlength=len(V)))[:,None]
                for _ in range(5):
                    av=np.zeros_like(move);np.add.at(av,ii,move[jj])
                    move=.35*move+.65*av/deg
                move*=root[:,None]
                cand=V+move
                if o.get("target_length") and attempt==1:
                    # Bounded tip-only correction against the measured
                    # component length; the multi-view render gate below
                    # and the collision check decide whether to retain it.
                    length=float(np.ptp(cand[:,2]));want=float(o["target_length"])
                    f=float(np.clip(want/max(.001,length),.96,1.04))
                    cand[:,2]+=(cand[:,2]-float(cand[:,2].max()))*(f-1)*root
                if penetrations(o,cand)<=penetrations(o,V) and np.max(np.linalg.norm(cand-V,axis=1))>1e-6:
                    setv(o,cand);changed+=1
            if not changed:trials.append({"iteration":attempt+1,"accepted":False,"reason":"no collision-safe correction"});break
            nextmask,nextscores=measure("trial"+str(attempt+1))
            ok=bool(np.mean(list(nextscores.values()))>np.mean(list(scores.values()))+.0001 and all(nextscores[n]>=scores[n]-.001 for n in scores))
            trials.append({"iteration":attempt+1,"before":scores,"trial":nextscores,"accepted":ok})
            if ok:masks,scores=nextmask,nextscores
            else:
                for o,V in backup.items():setv(o,V)
                break
        for hd in hairdata:
            n=hd["name"];items.extend([(diagnostic(initial_masks[n],expected[n]),n+" BEFORE %.1f%%"%(100*initial[n])),(diagnostic(masks[n],expected[n]),n+" AFTER %.1f%%"%(100*scores[n]))])
    finally:
        for o,x in prev.items():o.hide_render=x
        for o,ms in mats.items():
            for i,m in enumerate(ms):o.data.materials[i]=m
        scene.world.color=world
    # Also compare the actual textured assembled render and registered
    # hair-only source at the same camera and scale.
    for hd in hairdata:
        if hd["name"] not in ("front","left90","right90","back"):continue
        n=hd["name"];actual=render("p395_hair_textured_"+n+".jpg",hd["angle"],flat=True).convert("RGB")
        ref=Image.fromarray(hd["rgb"]).convert("RGB").transform((512,512),Image.Transform.AFFINE,affines[n],Image.Resampling.BICUBIC)
        overlay=Image.composite(Image.blend(actual,ref,.5),actual,Image.fromarray(expected[n].astype(np.uint8)*255))
        items.extend([(ref,n+" SOURCE"),(actual,n+" MODEL"),(overlay,n+" 50% OVERLAY")])
    montage(items,"p393_hair_overlay.jpg",cols=4,cell=320)
    rx,ry=scene.render.resolution_x,scene.render.resolution_y
    try:
        scene.render.resolution_x=scene.render.resolution_y=1024
        close=[]
        for a,n,c in ((0,"fringe",(0,0,.81)),(90,"side_left",(0,0,.64)),(270,"side_right",(0,0,.64)),(0,"hairline",(0,0,.88))):
            im=render("closeup_"+n+".jpg",a,center=c,zoom=.68)
            close.append((im,n+" close-up"))
        close.append((render("closeup_crown.jpg",0,e=65,center=(0,0,.85),zoom=.68),"crown close-up"))
        close.append((render("closeup_back.jpg",180,center=(0,0,.70),zoom=.68),"back close-up"))
        montage(close,"p395_closeup_review.jpg",cols=2,cell=768)
    finally:scene.render.resolution_x=rx;scene.render.resolution_y=ry
    final_dims={}
    for o in parts:
        if "target_length" not in o:continue
        V=np.array([tuple(v.co) for v in o.data.vertices])
        final_dims[o.name]={"target_length":float(o["target_length"]),"actual_length":float(np.ptp(V[:,2])),"relative_length_error":float(abs(np.ptp(V[:,2])-o["target_length"])/max(.001,o["target_length"]))}
    (O/"p393_hair_iou.json").write_text(json.dumps({"before":initial,"after":scores,"trials":trials,"source":"SAM2 masks from original full portraits","final_dimensions":final_dims,"quality90":all(v>=.9 for v in scores.values())},indent=2))
    return scores
def rig(parts,movable,scene):
    arm=bpy.data.armatures.new("P393 independent hair rig");rig=bpy.data.objects.new("Character_hair_rig",arm);scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT");rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode="EDIT")
    root=arm.edit_bones.new("hair_root");root.head=(0,0,.8);root.tail=(0,0,1)
    chains={}
    for o in parts:
        if not movable[o.name]:continue
        V=np.array([tuple(v.co) for v in o.data.vertices]);top=float(V[:,2].max());bot=float(V[:,2].min())
        if top-bot<.025:continue
        q=[]
        for t in (0,.33,.67,1):
            z=top-(top-bot)*t;ids=np.argsort(abs(V[:,2]-z))[:max(8,len(V)//50)];p=V[ids].mean(axis=0);p[2]=z;q.append(p)
        parent=root;names=[]
        for i in range(3):
            bone=arm.edit_bones.new(o.name+"_sway_"+str(i));bone.head=q[i];bone.tail=q[i+1];bone.parent=parent;bone.use_connect=i>0;names.append(bone.name);parent=bone
        chains[o.name]=(names,top,bot)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in parts:
        o.parent=rig;mod=o.modifiers.new("Hair sway","ARMATURE");mod.object=rig
        rootvg=o.vertex_groups.new(name="hair_root")
        if o.name not in chains:rootvg.add(list(range(len(o.data.vertices))),1,"REPLACE");continue
        names,top,bot=chains[o.name];groups=[rootvg]+[o.vertex_groups.new(name=n) for n in names]
        for v in o.data.vertices:
            t=float(np.clip((top-v.co.z)/max(.001,top-bot),0,1))*3;i=min(2,int(t));f=t-i;groups[i].add([v.index],1-f,"REPLACE");groups[i+1].add([v.index],f,"REPLACE")
    # No dynamic clearance validation yet; animation amplitude is zero until
    # a safe motion is evaluated. Bones remain accessible in GLB.
    rig["safe_sway_amplitude_proxy"]=0.
    return rig,chains


def smooth_expression_mesh(headV,headF,morphs,lm3,slit_boundary,seam,O):
    # Smooth differential deformation, not the entire expression or the
    # neutral likeness. Preserve eyelid/lip curves and all seam vertices.
    V=np.asarray(headV,float);edges=set()
    for f in headF:
        for i,j in enumerate(f):
            k=f[(i+1)%len(f)]
            if j!=k:edges.add(tuple(sorted((j,k))))
    ee=np.array(sorted(edges),int);aa=np.r_[ee[:,0],ee[:,1]];bb=np.r_[ee[:,1],ee[:,0]]
    deg=np.maximum(1,np.bincount(aa,minlength=len(V)))[:,None]
    def avg(x):
        out=np.zeros_like(x);np.add.at(out,aa,x[bb]);return out/deg
    protect_ids=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246,263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466,61,185,40,39,37,0,267,269,270,409,291,308,415,310,311,312,13,14,78,17,84,91,1,4,98,327,152]
    d=cKDTree(lm3[protect_ids]).query(V)[0];weight=(1-np.exp(-.5*(d/.011)**2))*np.clip((V[:,2]-seam)/.035,0,1)
    weight[np.asarray(slit_boundary,int)]=0.
    L=np.linalg.norm(V[ee[:,0]]-V[ee[:,1]],axis=1);valid=(L>1e-5)&(weight[ee].min(axis=1)>.45)
    def metric(x):
        T=np.linalg.norm((V+x)[ee[:,0]]-(V+x)[ee[:,1]],axis=1)
        return float(np.quantile(np.abs(np.log(np.maximum(T[valid],1e-7)/L[valid])),.95)) if valid.any() else 0.
    result={}
    for name,x in list(morphs.items()):
        if name.startswith(("blink","close_")):continue
        x=np.asarray(x,float);base=x.copy();score=metric(base);best=base;best_score=score
        for lam in (.15,.30,.45):
            q=base.copy()
            for _ in range(6):
                delta=avg(q)-q;mag=np.linalg.norm(delta,axis=1)
                delta*=np.minimum(1,.002/np.maximum(mag,1e-8))[:,None]
                q+=lam*weight[:,None]*delta
            shift=q-base;mag=np.linalg.norm(shift,axis=1);q=base+shift*np.minimum(1,.005/np.maximum(mag,1e-8))[:,None]
            v=metric(q)
            if v<best_score:best=q;best_score=v
        morphs[name]=best
        result[name]={"p95_edge_log_strain_before":score,"after":best_score,"accepted":bool(best_score<score),"max_adjustment":float(np.linalg.norm(best-base,axis=1).max())}
    (O/"p395_expression_mesh.json").write_text(json.dumps(result,indent=2));return result
