"""Source-only multiview outer shell and rail reconstruction for P495.
No head objects, anatomical landmarks, or head BVH are inputs to this
module. The images are independently drawn, not calibrated photographs.
"""
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import bpy

def sdf(m):return ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m)
def sample(im,xy):return ndi.map_coordinates(im,[xy[:,1],xy[:,0]],order=1,mode="constant",cval=-100.)
def project(v,p):
    p=np.atleast_2d(p)
    return np.column_stack(((p@v["r"]-v["rc"])/v["sc"]+v["cx"],v["cy"]+(v["uc"]-p@v["u"])/v["sy"]))
def ray(v,xy):
    r=v["rc"]+(xy[0]-v["cx"])*v["sc"];u=v["uc"]-(xy[1]-v["cy"])*v["sy"]
    return Vector(r*v["r"]+u*v["u"]+v["d"]*2.5),Vector(-v["d"])
def make_views(masks):
    names=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
    fy,fx=np.where(masks["front"][0])
    scale=1./(np.quantile(fy,.995)-np.quantile(fy,.005))
    out={}
    for k,n in enumerate(names):
        m,acc=masks[n]
        if n=="right":m=m[:,::-1].copy();acc=acc[:,::-1].copy()
        y,x=np.where(m);assert len(x)>100
        if k<8:
            a=k*np.pi/4;d=np.array([-np.sin(a),-np.cos(a),0.]);r=np.array([np.cos(a),-np.sin(a),0.]);u=np.array([0.,0.,1.])
            # Shared source pixel scale, top of hair aligned. Do not
            # derive either scale or width from a human head.
            top=float(np.quantile(y,.005));upper=m.copy();upper[int(np.quantile(y,.65)):]=False
            yy,xx=np.where(upper)
            cx=float((np.quantile(xx,.005)+np.quantile(xx,.995))/2)
            cy=top;uc=1.;rc=0.
        else:
            d=np.array([0.,0.,1. if n=="top" else -1.]);r=np.array([1.,0.,0.]);u=np.array([0.,1. if n=="top" else -1.,0.])
            cx=float((np.quantile(x,.005)+np.quantile(x,.995))/2);cy=float((np.quantile(y,.005)+np.quantile(y,.995))/2);uc=0.;rc=0.
        # Filled row spans are only outer silhouette bounds; opening
        # masks are retained separately for the visible shell.
        outer=np.zeros_like(m)
        for j in range(len(m)):
            cols=np.flatnonzero(m[j])
            if len(cols)>1:outer[j,cols[0]:cols[-1]+1]=True
        outer=ndi.binary_closing(outer,iterations=2)|m
        out[n]={"m":m,"acc":acc,"d":d,"r":r,"u":u,"sc":scale,"sy":scale,"cx":cx,"cy":cy,"rc":rc,"uc":uc,"sdf":sdf(m),"outer_sdf":sdf(outer),"acc_sdf":sdf(acc),"flip":n=="right"}
    return out

def create_mesh(name,verts,faces,material,scene,region):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();me.materials.append(material)
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);ob["groom_region"]=region
    for f in me.polygons:f.use_smooth=True
    return ob

def source_shell(views,scene,mat,A):
    # Source-only tolerant visual hull. Independent generated views
    # can disagree, so use robust 2nd/3rd worst silhouette support
    # rather than silently enforcing impossible exact intersection.
    v=views["front"];back=views["back"];side=views["left"]
    ys,xs=np.where(v["m"]);sz=v["sc"]
    width=(xs.max()-xs.min())*sz
    ys,xs=np.where(side["m"]);depth=(xs.max()-xs.min())*sz
    lo=np.array([-width*.70,-depth*.70,-.16]);hi=np.array([width*.70,depth*.70,1.09])
    step=.0075;axes=[np.arange(a,b+step,step) for a,b in zip(lo,hi)]
    shape=tuple(len(a) for a in axes);grid=np.stack(np.meshgrid(*axes,indexing="ij"),axis=-1).reshape(-1,3)
    field=np.empty(len(grid),np.float32);support_field=np.empty(len(grid),np.float32)
    gc=np.array([0.,0.,.68])
    for st in range(0,len(grid),100000):
        p=grid[st:st+100000];outer=[];visible=[];weights=[]
        radial=p-gc;radial/=np.maximum(1e-8,np.linalg.norm(radial,axis=1,keepdims=True))
        for n,w in views.items():
            xy=project(w,p);outer.append(sample(w["outer_sdf"],xy)*sz)
            if n=="bottom":continue
            facing=np.clip((radial@w["d"]-.15)/.7,0,1)
            visible.append(sample(w["sdf"],xy)*sz);weights.append(facing)
        vals=np.sort(np.array(outer),axis=0)
        # Top/bottom and diagonal disagreement tolerated by 2 views.
        out=vals[2]+.009
        w=np.asarray(weights);vis=np.asarray(visible)
        signed=np.sum(w*np.clip(vis,-.065,.045),axis=0)/np.maximum(w.sum(0),1e-8)
        field[st:st+len(p)]=out
        support_field[st:st+len(p)]=signed
    outer=ndi.gaussian_filter(field.reshape(shape),1.1)
    # A hollow wearable shell, not a solid scalp proxy. Interior is
    # inferred by offset from the outer source surface. Rear/nape is
    # allowed greater thickness according to its source volume.
    z=axes[2][None,None,:];y=axes[1][None,:,None]
    thickness=.032+.055*np.clip((y+.05)/max(.1,depth*.50),0,1)*np.clip((.68-z)/.28,0,1)
    inner=outer-thickness
    directional=ndi.gaussian_filter(support_field.reshape(shape),1.)
    shell=np.minimum(np.minimum(outer,-inner),directional+.006)
    # Keep only meaningful connected volume; tendrils are separately
    # formed from source rails, not floating voxel fragments.
    labels,count=ndi.label(shell>0)
    sizes=np.bincount(labels.ravel());sizes[0]=0
    good=np.flatnonzero(sizes>=max(100,int(sizes.max()*.002)))
    shell=np.where(np.isin(labels,good)| (shell<=0),shell,-step)
    shell=ndi.gaussian_filter(shell,.65)
    assert shell.max()>0,"source shell empty"
    verts,faces,_,_=marching_cubes(shell,0.,spacing=(step,step,step),allow_degenerate=False)
    verts+=lo
    # Outer source geometry is split by region at face boundaries;
    # all objects share identical seam coordinates.
    cen=verts[faces].mean(1)
    rg=np.full(len(faces),"rear_base",dtype="U20")
    rg[cen[:,1]<-.12]="front"
    rg[(abs(cen[:,0])>width*.26)&(cen[:,1]>=-.12)&(cen[:,1]<depth*.20)]="side"
    rg[(cen[:,1]>depth*.13)&(cen[:,2]<.52)]="nape_base"
    objects=[]
    for name in ("front","side","rear_base","nape_base"):
        f=faces[rg==name]
        if not len(f):continue
        ids,inv=np.unique(f.ravel(),return_inverse=True)
        ob=create_mesh("P495_source_shell_"+name,verts[ids],inv.reshape(-1,3),mat,scene,name);objects.append(ob)
    # Use complete source-derived shell only to lift source rails.
    tree=BVHTree.FromPolygons([Vector(x) for x in verts],[tuple(map(int,f)) for f in faces],all_triangles=True)
    A["source_shell"]={"grid":list(shape),"step":step,"source_width":float(width),"source_depth":float(depth),"vertices":len(verts),"faces":len(faces),"regions":{n:int((rg==n).sum()) for n in set(rg)},"head_used":False,"cavity":"inferred inward offset; not observed anatomy","outer_constraint":"robust third-worst of ten silhouettes; directional opening mask"}
    return objects,tree,gc

def lift_rails(tracks,views,tree,scene,materials,bundle,A):
    records=[]
    primary={"front":{"fringe","sweep","tendril"},"right":{"sweep","fringe","braid"},"left":{"sweep","fringe","braid"},"back":{"crown","braid","bun"},"top":{"crown","braid"}}
    for tid,n,g,co,ok in tracks:
        if g not in primary.get(n,set()) and not (g=="tendril" and n in ("right_45","left_45")):continue
        v=views[n];q=co[:,1];width=np.linalg.norm(co[:,2]-co[:,0],axis=1)*v["sc"]*.5
        ids=np.flatnonzero(ok)
        if len(ids)<20:continue
        t=np.linspace(0,1,160 if g=="bun" else 112)
        q=np.column_stack([np.interp(t,np.linspace(0,1,len(ids)),q[ids,k]) for k in range(2)])
        q=ndi.gaussian_filter1d(q,2.5,axis=0,mode="nearest")
        w=np.clip(ndi.gaussian_filter1d(np.interp(t,np.linspace(0,1,len(ids)),width[ids]),3.),.002 if g=="tendril" else .011,.070)
        pts=[];good=[]
        for xy in q:
            p,d=ray(v,xy);h,no,_,_=tree.ray_cast(p,d,5.)
            good.append(h is not None);pts.append(np.full(3,np.nan) if h is None else np.asarray(h))
        good=np.asarray(good);pts=np.asarray(pts)
        if good.sum()<12:continue
        ii=np.flatnonzero(good)
        # Preserve full measured source x/y projection, infer missing
        # depth from nearby supported stations (including hanging ends).
        dep=pts[good]@v["d"]
        depths=ndi.gaussian_filter1d(np.interp(np.arange(len(t)),ii,dep),3.)
        r=v["rc"]+(q[:,0]-v["cx"])*v["sc"];u=v["uc"]-(q[:,1]-v["cy"])*v["sy"]
        lift=.006+(.020 if g in ("bun","braid") else .009)*np.sin(np.pi*t)
        p=r[:,None]*v["r"]+u[:,None]*v["u"]+(depths+lift)[:,None]*v["d"]
        region={"fringe":"front","sweep":"front" if n=="front" else "side","crown":"rear_base","tendril":"tendril","braid":"braid","bun":"bun"}[g]
        # Keep the two measured edge rails, then use the widths for
        # continuous oval cross-sections and layered fine fibres.
        bundle("P495_rail_"+tid,p,w,region,20 if g in ("bun","braid") else 12)
        records.append({"id":tid,"view":n,"part":region,"stations":len(p),"source_supported_hits":int(good.sum()),"full_source_path_preserved":True,"estimated_depth":True})
    assert any(x["part"]=="bun" for x in records),"no bun source rails"
    A["source_rail_geometry"]=records
