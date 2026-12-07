"""P393 independent reference relief meshes + multi-view crown volume.
No generated radial bundles; head is used only for registration/cavity/placement.
The hidden depth of single-image panels is inferred, not measured.
Runs inside Blender."""
import bpy,bmesh,math,os,json
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path("work/p389")
def clean(im):
    arr=np.asarray(im.convert("RGBA")).copy();r,g,b=arr[:,:,:3].astype(float).transpose(2,0,1)
    pink=(r>g+12)&(b>g+5)&(b>r*.56)
    m=(arr[:,:,3]>127)&~pink
    # Keep meaningful disconnected locks; reject edge specks and chart markings.
    labs,num=ndi.label(m);cnt=np.bincount(labs.ravel());cnt[0]=0
    m=np.isin(labs,np.flatnonzero(cnt>=max(12,m.size*.001)))
    m=ndi.binary_closing(m,iterations=1)
    assert m.sum()>50,"no usable independent silhouette"
    return arr[:,:,:3],m
def texture(name,rgb,m,O,material):
    # Only dedicated hair pixels may enter the hair material. Remove
    # saturated background and mixed edge pixels BEFORE resizing.
    x=rgb.astype(float);r,g,b=x.transpose(2,0,1)
    ornament=name=="ribbon"
    pink=(r-g>15)&(b-g>8)&(b>r*.53)
    edge=ndi.binary_erosion(m,iterations=2)
    safe=edge&~pink
    if not ornament:
        safe&=(r>=b*.92)&(g>=b*.86)&(r-g<65)&(x.mean(axis=2)>42)
    if safe.sum()<20:safe=m&~pink
    assert safe.sum()>=10,"no uncontaminated texture pixels "+name
    ix=ndi.distance_transform_edt(~safe,return_distances=False,return_indices=True)
    arr=rgb[ix[0],ix[1]].astype(float)
    focused=name=="fringe" or name.startswith(("sideburn","side_lock"))
    # Preserve the source shading and broad strand pattern. Transfer only
    # fine hair-direction luminance detail from a separate clean hair crop.
    # No skin texture, no new image API, no arbitrary pink desaturation.
    if focused:
        detail=np.array(Image.open(ROOT/"strand_texture.png").convert("RGB"),float)
        dr,dg,db=detail.transpose(2,0,1)
        good=(dr>=dg)&(dg>=db*.87)&(dr-dg<60)&(dg>50)&~((dr-dg>15)&(db-dg>8))
        if good.sum()>20:
            di=ndi.distance_transform_edt(~good,return_distances=False,return_indices=True)
            d=detail[di[0],di[1]].mean(axis=2)
            d=ndi.gaussian_filter(d,(1.3,.55))-ndi.gaussian_filter(d,(4.,3.))
            noise=np.array(Image.fromarray(d.astype(np.float32)).resize((arr.shape[1],arr.shape[0]),Image.Resampling.BICUBIC))
            arr+=np.clip(noise,-12,12)[:,:,None]*.65
    # A second chroma guard also catches mixed fringe/rim pixels.
    if not ornament:
        ar,ag,ab=arr.transpose(2,0,1)
        bad=(ar-ag>15)&(ab-ag>8)&(ab>ar*.53)
        if bad.any() and (~bad).any():
            k=ndi.distance_transform_edt(bad,return_distances=False,return_indices=True);arr=arr[k[0],k[1]]
    size=2048 if focused or name=="scalp_liner" else 1024
    im=Image.fromarray(np.uint8(np.clip(arr,0,255))).resize((size,size),Image.Resampling.LANCZOS)
    if not ornament:
        # Common calibrated hair chroma from a clean source strand crop,
        # not the baked pink/dark shadow of a projected side panel.
        detail=np.array(Image.open(ROOT/"strand_texture.png").convert("RGB"),float)
        dr,dg,db=detail.transpose(2,0,1)
        good=(dr>dg)&(dg>=db*.95)&(dr-dg<48)&(dg>85)&(dg<245)
        assert good.sum()>20,"insufficient hair palette evidence"
        pal=np.median(detail[good],axis=0)
        lo,hi=np.quantile(detail[good].mean(axis=1),[.12,.92])
        a=np.asarray(im,dtype=np.float32);lum=a.mean(axis=2)
        # Remove low-frequency baked shading, preserve source strand relief.
        low=np.array(Image.fromarray(np.uint8(np.clip(lum,0,255))).resize((64,64),Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=3)).resize((size,size),Image.Resampling.BILINEAR),dtype=np.float32)
        lum=np.clip(.45*lum+.55*(lum-low+float(pal.mean())),lo-12,hi+12)
        # Fine longitudinal fiber shading: derived amplitude from source
        # high-frequency detail; procedural phase is explicitly inferred.
        rng=np.random.default_rng(395)
        u=np.arange(size,dtype=np.float32)[None,:]/size;v=np.arange(size,dtype=np.float32)[:,None]/size
        count=120 if name=="scalp_liner" else (64 if focused else 75)
        phase=2*np.pi*(count*u+.22*np.sin(v*5+u*8)+.12*np.sin(v*11))
        fiber=(np.sin(phase)*.65+np.sin(phase*1.91+.7)*.35)
        amp=float(np.clip(np.std(detail[good].mean(axis=1))*.20,2.5,8.))
        lum+=amp*fiber
        # Constrain RGB differences to the observed hair palette rather than
        # simply desaturating the visible red patch. Ribbon stays untouched.
        chroma=pal-pal.mean()
        out=lum[:,:,None]+chroma[None,None,:]
        im=Image.fromarray(np.uint8(np.clip(out,0,255)))
    if focused:im=im.filter(ImageFilter.UnsharpMask(radius=1.2,percent=35,threshold=3))
    p=O/("p393_tex_"+name+".png");im.save(p)
    mat=material("P393 isolated "+name,(.65,.49,.39));nodes=mat.node_tree.nodes;bs=nodes.get("Principled BSDF")
    tx=nodes.new("ShaderNodeTexImage");tx.image=bpy.data.images.load(str(p.resolve()),check_existing=False);tx.image.pack();tx.interpolation="Linear";tx.extension="EXTEND";nodes.active=tx
    mat.node_tree.links.new(tx.outputs["Color"],bs.inputs["Base Color"]);bs.inputs["Roughness"].default_value=.58
    mat["source_texture_only"]=True;mat["texture_size"]=size;mat["excluded_native_pixels"]=int((m&~safe).sum())
    return mat
def normals(ob):
    bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
    for f in ob.data.polygons:f.use_smooth=True
    ob.data.update()
def obj_from(name,V,F,UV,mat,mesh):
    ob=mesh("Character_hair_"+name,V,F,mat);normals(ob)
    uv=ob.data.uv_layers.new(name="Independent source UV")
    for p in ob.data.polygons:
        for li in p.loop_indices:uv.data[li].uv=UV[ob.data.loops[li].vertex_index]
    return ob
def panel_volume(m):
    # 2D signed distance produces a real closed, rounded relief of the
    # observed silhouette, including the negative spaces between locks.
    # No fixed number of hair strands or generated tube centers.
    # Correct native pixel stair steps in a 4K working mask INSIDE Blender.
    # Supersampling is interpolation, not new source evidence. Preserve
    # isolated tips and use a continuous antialiased signed-distance field.
    W,H=144,144
    # Pad before interpolation: hair tips may extend to the crop boundary.
    # Clipping a marching-cubes vertex to [0,1] creates flat, jagged rims.
    pad=3;mh,mw=m.shape
    hi=Image.fromarray(np.pad(m.astype(np.uint8)*255,pad)).resize((4096,4096),Image.Resampling.LANCZOS)
    hi=hi.filter(ImageFilter.GaussianBlur(radius=max(5.,4096/max(m.shape)*.70)))
    alpha=np.asarray(hi.resize((W,H),Image.Resampling.LANCZOS),dtype=float)/255.
    alpha=np.pad(alpha,2);mm=alpha>=.5
    assert mm.any(),"corrected hair silhouette is empty"
    s=ndi.distance_transform_edt(mm)-ndi.distance_transform_edt(~mm)
    s=np.sign(s)*np.maximum(abs(s)-.5,0)
    edge=ndi.binary_dilation(mm)^ndi.binary_erosion(mm)
    s[edge]=np.clip((alpha[edge]-.5)*2,-1.,1.)
    s=ndi.gaussian_filter(s,.85)
    # Rounded elliptic section with continuously tapered contour.
    scale=max(1.,float(np.quantile(s[mm],.85)))
    zz=np.linspace(-1.15,1.15,23)
    field=np.minimum(s,scale)[:,:,None]-scale*zz[None,None,:]**2
    v,f,_,_=marching_cubes(field.astype(np.float32),0,allow_degenerate=False)
    u=((v[:,1]-2+.5)/W*(mw+2*pad)-pad-.5)/max(1,mw-1)
    t=((v[:,0]-2+.5)/H*(mh+2*pad)-pad-.5)/max(1,mh-1)
    q=np.interp(v[:,2],np.arange(len(zz)),zz)
    return np.stack((u,t,q),axis=1),f
def bbox(m):
    y,x=np.nonzero(m);return int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)
def view_coord(hd,v,x,y):
    return (x*hd["scale"]+hd["offset"][0]-v["cx"])/v["h"],1-(y*hd["scale"]+hd["offset"][1]-v["q"]["top"])/v["h"]
def region(data,views,n,x0,y0,x1,y1):
    hd=data[n];m=hd["clean_mask"];bx,by,ex,ey=bbox(m);w=ex-bx;h=ey-by
    yy,xx=np.indices(m.shape);sel=m&(xx>=bx+x0*w)&(xx<bx+x1*w)&(yy>=by+y0*h)&(yy<by+y1*h)
    if sel.sum()<20:raise RuntimeError("empty observed region "+n+str((x0,y0,x1,y1)))
    x,y,X,Y=bbox(sel);lo,top=view_coord(hd,views[n],x,y);hi,bot=view_coord(hd,views[n],X,Y)
    return (lo,hi,bot,top)
def assembled_component(data,views,n,name,region_bounds):
    """Measured visible silhouette on the assembled hair reference.
    Normalized semantic windows separate overlapping components; occluded
    roots and the attribution of touching pixels remain inferred."""
    hd=data[n];m=hd["clean_mask"].copy();x,y,X,Y=bbox(m);w=X-x;h=Y-y
    yy,xx=np.indices(m.shape);u=(xx-x)/max(1,w-1);t=(yy-y)/max(1,h-1)
    l,top,r,bot=region_bounds
    # Do not truncate long tips using a common height or an isolated panel.
    sel=m&(u>=l)&(u<=r)&(t>=top)&(t<=bot)
    if name=="fringe":
        # Upper/front fringe has a short central V and longer outer locks.
        # Exclude the braided outer sides, and follow the continuous first
        # visible run from the crown down each column, not a rectangular slab.
        sel[:]=False
        for col in range(x,X):
            v=(col-x)/max(1,w-1)
            if not l<=v<=r:continue
            ys=np.flatnonzero(m[:,col]&(t[:,col]>=top)&(t[:,col]<=bot))
            if not len(ys):continue
            runs=np.split(ys,np.flatnonzero(np.diff(ys)>2)+1)
            # The upper connected run is the observable frontal hair; lower
            # separated components are the hanging sideburns.
            runs=[a for a in runs if len(a)>=3]
            if not runs:continue
            a=runs[0]
            if (a[0]-y)/max(1,h-1)>.32:continue
            sel[a,col]=m[a,col]
        # Remove the outer braid corners. The inner tips stay source-derived.
        sel&=(abs(u-.5)<=.34-.055*np.clip((.22-t)/.22,0,1))
    lab,_=ndi.label(sel);counts=np.bincount(lab.ravel());counts[0]=0
    sel=np.isin(lab,np.flatnonzero(counts>=max(10,int(sel.sum()*.008))))
    assert sel.sum()>35,(name,"insufficient assembled source mask")
    x0,y0,x1,y1=bbox(sel)
    lo,zhi=view_coord(hd,views[n],x0,y0);hi,zlo=view_coord(hd,views[n],x1,y1)
    # Each row includes actual visible intervals, not a filled bounding box.
    rows=[]
    for k in range(y0,y1):
        ids=np.flatnonzero(sel[k])
        if len(ids):
            runs=np.split(ids,np.flatnonzero(np.diff(ids)>1)+1)
            rows.append([int(k),[[int(a[0]),int(a[-1])] for a in runs]])
    return sel[y0:y1,x0:x1],(lo,hi,zlo,zhi),{"view":n,"native_box":[x0,y0,x1,y1],"visible_rows":rows,"native_height_pixels":y1-y0,"native_width_pixels":x1-x0,"semantic_window":list(region_bounds),"occluded_root_inferred":True}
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
def build(headV,headF,skin,hairdata,views,mesh,material,O,montage,lm3):
    """Hair shape from independent images, attachment from actual head surface.
    Camera-facing depth fields are ray sampled; no fixed side/rear planes.
    A closed scalp liner follows the measured full scalp through the nape."""
    data={d["name"]:d for d in hairdata}
    for n,hd in data.items():
        im=Image.open(Path(os.environ["FACE_SHEET"]).parent/"hair_only"/(n+".png"))
        rgb,m=clean(im);hd["rgb"]=rgb;hd["clean_mask"]=m;hd["color_mask"]=m
    assert all(n in data for n in ("front","left90","right90","back"))
    sv=[skin.matrix_world@v.co for v in skin.data.vertices]
    sf=[tuple(p.vertices) for p in skin.data.polygons]
    tree=BVHTree.FromPolygons(sv,sf,all_triangles=False)
    # Attachment queries on pre-split fitted head preserve the original
    # full scalp, independently of facial feature patch topology.
    scalp_tree=BVHTree.FromPolygons([Vector(v) for v in headV],headF,all_triangles=False)
    parts=[];records={};movable={}
    ztop=float(headV[:,2].max())
    cran=headV[(headV[:,2]>.64)&(headV[:,2]<.94)]
    center=np.median(cran,axis=0);center[2]=.72
    eyez=float(np.mean(lm3[[33,133,263,362],2]))
    earz=float(np.mean(lm3[[234,454],2]))
    chin=float(lm3[152,2])
    forehead=float(lm3[10,2])
    # Anatomical heights constrain hairline, independent image determines
    # actual outer hair silhouette. Ear/nape anchors are inferred from
    # fitted surface and jaw, not assumed to be present in isolated source.
    # Upper ear is measured from the fitted lateral surface, excluding jaw.
    # The face-oval landmark alone is not an ear root.
    ear_heights={}
    for side,sgn in (("L",-1),("R",1)):
        lat=headV[(headV[:,2]>earz-.10)&(headV[:,2]<earz+.13)&(headV[:,1]>-.045)&(headV[:,1]<.13)]
        if len(lat)>20:
            out=lat[sgn*lat[:,0]>=np.quantile(sgn*lat[:,0],.85)]
            ear_heights[side]=float(np.quantile(out[:,2],.90))
        else:ear_heights[side]=float(earz+.055)
    front_edge=float(np.clip(max(forehead-.012,eyez+.135),eyez+.09,ztop-.055))
    side_edge=float(np.clip(max(ear_heights.values())+.018,chin+.12,ztop-.075))
    rear_edge=float(np.clip(chin+.105,.26,side_edge-.025))
    def direction(n):
        ang=math.radians(data[n]["angle"])
        return np.array([math.cos(ang),math.sin(ang),0.]),np.array([math.sin(ang),-math.cos(ang),0.])
    def proj(n,p):
        hd=data[n];v=views[n];axis,_=direction(n)
        return ((v["cx"]+float(p@axis)*v["h"]-hd["offset"][0])/hd["scale"],(v["q"]["top"]+(1-p[2])*v["h"]-hd["offset"][1])/hd["scale"])
    def observed(n,p):
        x,y=proj(n,p);m=data[n]["clean_mask"];i,j=int(round(y)),int(round(x))
        return 0<=i<m.shape[0] and 0<=j<m.shape[1] and bool(m[i,j])
    def surface(axis,d,u,z,tree0=scalp_tree):
        p=axis*u+d*2+np.array([0.,0.,z]);hit,n,_,_=tree0.ray_cast(Vector(p),Vector(-d),4)
        return (np.asarray(hit),np.asarray(n)) if hit is not None else (None,None)
    def scan(V):
        count=0;worst=0.;ds=[]
        for p in V:
            hit,n,_,dist=tree.find_nearest(Vector(p))
            if hit is None:continue
            s=float((Vector(p)-hit).dot(n));ds.append(abs(s))
            if s<-.001:count+=1;worst=max(worst,-s)
        return {"count":count,"max_depth":float(worst),"p50_distance":float(np.median(ds)) if ds else None}
    # Full circumference attachment liner. Every inner position comes
    # from the actual scalp surface (ray intersection), not a convex hull.
    # Hair source affects outer thickness and lower coverage; no hair
    # strand paths are procedurally generated from the head.
    N_mesh=144;measurement_factor=10;N=N_mesh*measurement_factor;R=58;theta=np.linspace(-math.pi/2,3*math.pi/2,N,endpoint=False)
    inner=np.empty((R,N,3));outer=np.empty_like(inner);edge=[];thickness=np.empty((R,N));hits=0
    def edgez(th):
        facing=-math.sin(th)
        side="L" if math.cos(th)<0 else "R"
        local=float(np.clip(ear_heights[side]+.018,chin+.12,ztop-.075))
        if facing>=0:return local+(front_edge-local)*facing**.65
        return local+(rear_edge-local)*(-facing)**.75
    # Trace a closed root boundary on the actual bald surface. Only the
    # crown-connected hair mask is eligible; hanging locks cannot extend
    # the liner down over the forehead or pinna. Hidden roots are inferred.
    boundary=[];supported=[]
    for th in theta:
        d=np.array([math.cos(th),math.sin(th),0.])
        floor=edgez(th);candidate=floor;found=False
        for z in np.linspace(min(ztop-.012,floor+.11),floor,25):
            o=np.array([center[0],center[1],z])+d*2
            hit,n,_,_=scalp_tree.ray_cast(Vector(o),Vector(-d),4)
            if hit is None:continue
            p=np.array(hit);nn=np.array(n)
            if nn@d<0:nn=-nn
            relevant=[v for v in data if direction(v)[1]@nn>.50]
            if not relevant:continue
            # Test actual registered crown evidence just outside scalp,
            # with a small upward continuity check, not a full hair bbox.
            ok=sum(observed(v,p+nn*.006) and observed(v,p+nn*.006+np.array([0,0,.018])) for v in relevant)
            if ok>=math.ceil(len(relevant)*.67):candidate=float(z);found=True
            elif found:break
        boundary.append(candidate if found else min(ztop-.015,floor+.025))
        supported.append(found)
    boundary=np.maximum(ndi.gaussian_filter1d(np.array(boundary),3*measurement_factor,mode="wrap"),np.array([edgez(t) for t in theta]))
    boundary=np.minimum(boundary,ztop-.012)
    # Calibrate source hair thickness over the entire scalp, including
    # the lateral and nape region, using visible-view support.
    for j,th in enumerate(theta):
        d=np.array([math.cos(th),math.sin(th),0.]);axis=np.array([-d[1],d[0],0.])
        lower=float(boundary[j]);edge.append(lower)
        for i,t in enumerate(np.linspace(0,1,R)):
            z=ztop-.004-(ztop-.004-lower)*t
            ray_origin=np.array([center[0],center[1],z])+d*2
            hit,n,_,_=scalp_tree.ray_cast(Vector(ray_origin),Vector(-d),4)
            if hit is None:
                hit,n,_,_=scalp_tree.find_nearest(Vector(np.array([center[0],center[1],z])+d*.12))
            else:hits+=1
            assert hit is not None,"scalp attachment ray failed"
            p=np.array(hit);normal=np.array(n)
            if normal@d<0:normal=-normal
            normal/=max(np.linalg.norm(normal),1e-8)
            # Upper crown normals may be vertical; lower circumference
            # follows the actual scalp, not the cheek or front face below brow.
            inner[i,j]=p+normal*.0015
            relevant=[v for v in data if direction(v)[1]@normal>.35]
            ext=.012
            for test in np.linspace(.012,.095,18):
                if relevant and sum(observed(v,p+normal*test) for v in relevant)>=math.ceil(len(relevant)*.6):ext=float(test)
                else:break
            thickness[i,j]=ext
            outer[i,j]=p+normal*ext
    # Smooth thickness only, not the measured attachment surface.
    sm=ndi.gaussian_filter(thickness,(1.2,1.8*measurement_factor),mode=("nearest","wrap"))
    # Bulk follows the measured source envelope; keep the liner thinner near
    # the hairline so it does not appear as a single thick cap.
    tgrid=np.linspace(0,1,R)[:,None]
    # Eliminate the thick visible under-fringe/ear shelf. The liner is
    # feathered to scalp at its rim; upper crown retains source volume.
    fade=np.clip((1-tgrid)/.38,0,1);fade=fade*fade*(3-2*fade)
    sm=.0022+(np.minimum(sm,.065)-.0022)*fade
    # Local source luminance variation is a small relief cue, not a new
    # measured depth. Sample the front/side/back images by facing azimuth.
    relief=np.zeros((R,N));validrel=np.zeros((R,N),bool)
    bands={}
    for n,hd in data.items():
        lum=hd["rgb"].astype(float).mean(axis=2);bands[n]=ndi.gaussian_filter(lum,1.2)-ndi.gaussian_filter(lum,4.0)
    for j,th in enumerate(theta):
        d=np.array([math.cos(th),math.sin(th),0.]);n=max(data,key=lambda k:float(direction(k)[1]@d));hd=data[n];band=bands[n]
        for i in range(R):
            x,y=proj(n,outer[i,j]);xx=int(round(x));yy=int(round(y))
            if 0<=yy<band.shape[0] and 0<=xx<band.shape[1] and hd["clean_mask"][yy,xx]:relief[i,j]=float(np.clip(band[yy,xx]/255,-.15,.15))*.035;validrel[i,j]=True
    sm+=ndi.gaussian_filter(relief,(.8,.8*measurement_factor),mode=("nearest","wrap"))*np.sin(np.pi*tgrid)**.5
    delta=outer-inner;delta/=np.maximum(np.linalg.norm(delta,axis=2,keepdims=True),1e-8)
    outer=inner+delta*np.maximum(.0007,sm-.0015)[:,:,None]
    # Suppress ray-switch ridges at the cranial pole and above the ears.
    # Smooth only the exposed surface, preserve its measured overall size.
    rawouter=outer.copy()
    for c in range(3):
        smoothed=ndi.gaussian_filter(outer[:,:,c],(1.5,2.5*measurement_factor),mode=("nearest","wrap"))
        w=(.45+.35*(1-tgrid))*(1-.65*tgrid**4)
        outer[:,:,c]=outer[:,:,c]*(1-w)+smoothed*w
    # Keep surface outside the scalp attachment after smoothing.
    along=np.sum((outer-inner)*delta,axis=2)
    outer+=delta*np.maximum(.0007-along,0)[:,:,None]
    # Preserve mobile mesh size: dense observations influence the smoothed
    # thickness/relief field, then export at the original topology density.
    measured_samples=R*N;dense_circumference=inner[-1].tolist()
    inner=inner[:,::measurement_factor].copy();outer=outer[:,::measurement_factor].copy();sm=sm[:,::measurement_factor].copy();N=N_mesh
    # Close the top and lower rim with quads; no horizontal shelf.
    V=np.concatenate((outer.reshape(-1,3),inner.reshape(-1,3)))
    F=[];uvs=[];size=R*N
    for layer in (0,1):
        off=layer*size
        for i in range(R-1):
            for j in range(N):
                k=(j+1)%N;f=(off+i*N+j,off+i*N+k,off+(i+1)*N+k,off+(i+1)*N+j)
                F.append(f if layer==0 else f[::-1])
        # Top ring is closed below with explicit nondegenerate pole fans.
    for j in range(N):
        k=(j+1)%N;i=(R-1)*N
        F.append((i+j,i+k,size+i+k,size+i+j))
    # Explicit centered pole triangles replace the nonplanar n-gons that
    # produced spike fans and collapsed UVs in the top-down viewer.
    poleids=[]
    for layer,ring in ((0,outer[0]),(1,inner[0])):
        center0=ring.mean(axis=0);center0[2]=max(float(ring[:,2].max()),float(ztop+(.009 if layer==0 else .001)))
        idx=len(V);V=np.vstack((V,center0));poleids.append(idx)
        for j in range(N):
            k=(j+1)%N
            f=(idx,j,k) if layer==0 else (idx,size+k,size+j)
            F.append(f)
    # Source strand crop, with each longitudinal section of UV running
    # crown-to-hairline. No ribbon/background pixels enter this material.
    cr,cm=clean(Image.open(ROOT/"strand_texture.png").convert("RGBA"))
    mat=texture("scalp_liner",cr,cm,O,material)
    ob=mesh("Character_hair_crown",V,F,mat);normals(ob);uv=ob.data.uv_layers.new(name="Scalp longitudinal UV")
    for p in ob.data.polygons:
        ids=[ob.data.loops[li].vertex_index for li in p.loop_indices]
        js=[idx%size%N for idx in ids if idx not in poleids];seam=max(js)-min(js)>N/2
        us=[(j+N if seam and j<N/2 else j)/N for j in js]
        for li,idx in zip(p.loop_indices,ids):
            if idx in poleids:uv.data[li].uv=(sum(us)/len(us),1.)
            else:
                v=idx%size;i=v//N;j=v%N;u=(j+N if seam and j<N/2 else j)/N
                uv.data[li].uv=(u,1-i/(R-1))
    parts.append(ob);movable[ob.name]=False
    cv=list(outer.reshape(-1,3))+[V[poleids[0]]]
    cf=[tuple(size if i==poleids[0] else i for i in f) for f in F if all(i<size or i==poleids[0] for i in f)]
    crown_tree=BVHTree.FromPolygons([Vector(v) for v in cv],cf,all_triangles=False)
    records["crown"]={"pole_fan_rebuilt":True,"outer_surface_smoothed":True,"outer_thickness_min_max":[float(sm.min()),float(sm.max())],"method":"actual full scalp ray surface inner liner; source-supported outer volume","ray_hits":hits,"samples":measured_samples,"baseline_samples":R*N,"measurement_factor":measurement_factor,"mesh_samples":R*N,"hairline_heights":{"front":front_edge,"side":side_edge,"nape":rear_edge},"collision":scan(V),"inner_clearance":.0015}
    (O/"p394_scalp_surface.json").write_text(json.dumps({"anchors":{"forehead":forehead,"eye":eyez,"ear":earz,"chin":chin,"front_edge":front_edge,"side_edge":side_edge,"nape":rear_edge},"circumference_xyz":dense_circumference,"surface_samples":measured_samples,"baseline_samples":R*N,"measurement_factor":measurement_factor,"mesh_samples":R*N,"actual_hit_count":hits,"nape_is_inferred":True,"boundary_method":"registered crown mask continuity and lateral scalp ear guards; hidden roots inferred","ear_upper_surface_proxy":ear_heights,"boundary_z":boundary.tolist(),"source_supported_fraction":float(np.mean(supported)),"rim_thickness":.0007},indent=2))
    # Independent relief contours are curved through the full head surface.
    # Each pixel-space cross section has a real ray-measured depth. Below
    # the attachment band the free locks extend smoothly from their roots.
    # A smooth shared depth field is fitted rather than moving mesh vertices
    # independently, and the same field applies to both sides of the relief.
    def panel(name,n,box,depth,move=True,file=None,attached_all=False,assembled_window=None):
        rgb,m=clean(Image.open(file or ROOT/("part_"+name+".png")).convert("RGBA"))
        x,y,X,Y=bbox(m);rgb=rgb[y:Y,x:X];m=m[y:Y,x:X]
        observed_component=None
        geom_mask=m
        if assembled_window is not None:
            geom_mask,box,observed_component=assembled_component(data,views,n,name,assembled_window)
        q,F=panel_volume(geom_mask);lo,hi,bot,top=box
        axis,d=direction(n)
        # Fit independent component mask to assembled dedicated hair view.
        # Preserve the reference hair proportions, not the portrait hairstyle.
        source_box=list(box);hd=data[n];v0=views[n]
        part=np.asarray(Image.fromarray(m.astype(np.uint8)*255).resize((96,96),Image.Resampling.LANCZOS))>=128
        ty,tx=np.indices(part.shape);tx=tx/95.;ty=ty/95.
        targetmask=hd["clean_mask"].astype(float)
        sw=hi-lo;sh=top-bot;cx0=(lo+hi)/2;cz0=(top+bot)/2
        best=None
        for sx in (.9,1.,1.1):
            for sz in (.9,1.,1.1):
                for dx in (-.04,0.,.04):
                    for dz in (-.04,0.,.04):
                        w=sw*sx;h=sh*sz;c=cx0+dx*sw;z0=cz0+dz*sh
                        xx=(v0["cx"]+(c+(tx-.5)*w)*v0["h"]-hd["offset"][0])/hd["scale"]
                        yy=(v0["q"]["top"]+(1-(z0+(.5-ty)*h))*v0["h"]-hd["offset"][1])/hd["scale"]
                        obs=ndi.map_coordinates(targetmask,[yy,xx],order=1,mode="constant",cval=0)>.5
                        overlap=(obs&part).sum()
                        score=.55*overlap/max(1,part.sum())+.45*overlap/max(1,(obs|part).sum())-.12*(abs(sx-1)+abs(sz-1))-.15*(abs(dx)+abs(dz))
                        if best is None or score>best[0]:best=(float(score),c-w/2,c+w/2,z0-h/2,z0+h/2)
        if name!="ribbon" and observed_component is None:_,lo,hi,bot,top=best
        # Observed assembled extent overrides isolated-part fit; no arbitrary
        # brow clipping and no 10% shrink/expand of the measured tip.
        assert top>bot+.008,(name,box)
        width=hi-lo
        if name.startswith("braid"):depth=float(np.clip(width*.13,.012,.032))
        elif name.startswith("sideburn"):depth=float(np.clip(width*.12,.004,.015))
        elif name=="fringe":depth=float(np.clip(width*.055,.009,.022))
        elif name!="ribbon":depth=float(np.clip(width*.09,.009,.036))
        placement={"seed_box":source_box,"hair_reference_fit":best[0] if name!="ribbon" else None,"target_length":float(top-bot),"target_width":float(hi-lo),"inferred_half_depth":depth,"length_basis":"assembled_visible_mask" if observed_component is not None else "independent_template_fit","assembled_measurement":observed_component}
        G=65;W=(65-1)*measurement_factor+1;us=np.linspace(lo,hi,W);zs=np.linspace(top,bot,G)
        depths=np.full((G,W),np.nan);actual=np.zeros((G,W),bool)
        for iy,z in enumerate(zs):
            for ix,u in enumerate(us):
                p,_=surface(axis,d,float(u),float(z))
                if p is not None:depths[iy,ix]=float(p@d);actual[iy,ix]=True
        assert actual.any(),name+" has no attachment surface in registered projection"
        indices=ndi.distance_transform_edt(~actual,sampling=(1.0,1.0/measurement_factor),return_distances=False,return_indices=True)
        filled=depths[indices[0],indices[1]]
        # All roots follow the measured surface. For long hanging regions,
        # continue the root field along a smooth free curve, but keep actual
        # head/neck as a lower bound where there is a collision risk.
        # Fringe and braid remain curved for the entire attached length.
        hanging=name=="fringe" or name.startswith(("sideburn","side_lock")) or name=="rear_hair"
        fraction=(.16 if name=="fringe" else .19) if hanging else (.80 if attached_all else .28)
        anchor=max(3,min(G-2,int(fraction*(G-1))))
        root_field=ndi.gaussian_filter(filled,(1.0,1.0*measurement_factor))
        field=root_field.copy()
        for iy in range(anchor+1,G):
            t=(iy-anchor)/max(1,G-1-anchor)
            # Free lock follows a smooth downward gravity guide instead of
            # being reprojected onto the cheek, ear or neck at every row.
            bend=(.008 if name=="fringe" else .014)*math.sin(math.pi*t/2)
            slope=np.clip((root_field[anchor]-root_field[max(0,anchor-3)])/3,-.0015,.0015)
            field[iy]=root_field[anchor]+slope*min(iy-anchor,8)+bend
        # Use actual final skin for a collision envelope, including the
        # facial patches and neck (not just the cranial reference).
        collision=np.full((G,W),np.nan)
        for iy,z in enumerate(zs):
            for ix,u in enumerate(us):
                p,_=surface(axis,d,float(u),float(z),tree)
                if p is not None:collision[iy,ix]=float(p@d)
        exists=np.isfinite(collision)
        # Attached features must lie over the crown outer surface, not under it.
        if name.startswith(("braid","side_lock")) or name in ("fringe","ribbon","rear_hair"):
            for iy,z in enumerate(zs):
                for ix,u0 in enumerate(us):
                    p,_=surface(axis,d,float(u0),float(z),crown_tree)
                    if p is not None and iy<=anchor:
                        field[iy,ix]=max(field[iy,ix],float(p@d)-.002)
        # Collision envelope must not become a second skin projection.
        # For hanging locks use a smoothed upper envelope over nearby rows
        # and columns so they bridge the pinna instead of copying its relief.
        if hanging:
            env=np.where(exists,collision,-10.)
            env=ndi.maximum_filter(env,size=(5,4*measurement_factor+1))
            safe=env>-9.
            field=np.where(safe,np.maximum(field,env+.002),field)
            field=ndi.gaussian_filter(field,(1.6,1.5*measurement_factor))
            field=np.where(safe,np.maximum(field,env+.002),field)
        else:
            field=np.where(exists,np.maximum(field,collision),field)
            field=ndi.gaussian_filter(field,(.75,.75*measurement_factor))
            field=np.where(exists,np.maximum(field,collision),field)
        # Liner and hair parts overlap slightly at attachment, but no
        # inward motion through skin. Preserve the source shape in UV.
        u,t,k=q.T
        # Normalize the smooth boundary to measured source dimensions
        # without clipping individual points at the ends.
        u=(u-u.min())/max(1e-6,np.ptp(u));t=(t-t.min())/max(1e-6,np.ptp(t))
        horiz=lo+(hi-lo)*u;z=top-(top-bot)*t
        base=ndi.map_coordinates(field,[t*(G-1),u*(W-1)],order=1,mode="nearest")
        # Root inner face near skin; braid has real rounded thickness
        # around the actual side surface instead of a suspended plate.
        clearance=.0025 if name!="ribbon" else .008
        V=horiz[:,None]*axis[None,:]+z[:,None]*np.array([0,0,1.])+((base+clearance+depth*(k+1))[:,None])*d[None,:]
        # Check collision for actual mesh; adjust the entire depth FIELD
        # smoothly from penetration residuals, never snap individual verts.
        before=scan(V);trials=[]
        for it in range(4):
            residual=np.zeros((G,W));num=0
            for j,p in enumerate(V):
                hit,n0,_,_=tree.find_nearest(Vector(p))
                if hit is None:continue
                n0=np.array(n0);signed=float((p-np.array(hit))@n0)
                facing=float(n0@d)
                if signed<-.001 and facing>.15:
                    iy=int(round(t[j]*(G-1)));ix=int(round(u[j]*(W-1)))
                    residual[iy,ix]=max(residual[iy,ix],min(.025,(-signed+.0015)/facing));num+=1
            if not num:break
            correction=ndi.maximum_filter(residual,size=(5,4*measurement_factor+1));correction=ndi.gaussian_filter(correction,(.9,.9*measurement_factor))
            field+=correction;dv=ndi.map_coordinates(correction,[t*(G-1),u*(W-1)],order=1,mode="nearest")
            V+=dv[:,None]*d
            trials.append({"iteration":it+1,"violating_samples":num,"max_field_adjustment":float(correction.max())})
        # Nonshrinking mesh smoothing with length, width and collision checks.
        before_smooth=scan(V);start=V.copy()
        edges=np.concatenate((F[:,[0,1]],F[:,[1,2]],F[:,[2,0]]),axis=0)
        edges=np.unique(np.concatenate((edges,edges[:,::-1]),axis=0),axis=0)
        ii,jj=edges.T;deg=np.maximum(1,np.bincount(ii,minlength=len(V)))[:,None]
        def mean_neighbour(P):
            avg=np.zeros_like(P);np.add.at(avg,ii,P[jj]);return avg/deg
        rough0=float(np.mean(np.linalg.norm(V-mean_neighbour(V),axis=1)))
        weight=.25+.75*np.clip(t/.18,0,1)
        for _ in range(16 if name=="fringe" or name.startswith(("sideburn","side_lock")) else 8):
            for lam in (.48,-.49):V+=lam*(mean_neighbour(V)-V)*weight[:,None]
            disp=V-start;length=np.linalg.norm(disp,axis=1)
            V=start+disp*np.minimum(1,.0018/np.maximum(length,1e-9))[:,None]
        rough1=float(np.mean(np.linalg.norm(V-mean_neighbour(V),axis=1)))
        post=scan(V);ex=np.ptp(start,axis=0)
        ok=bool(rough1<rough0 and post["count"]<=before_smooth["count"] and np.all(abs(np.ptp(V,axis=0)-ex)<=np.maximum(.0015,ex*.015)))
        if not ok:V=start
        placement["smooth"]={"accepted":ok,"roughness_before":rough0,"roughness_after":rough1 if ok else rough0}
        placement["actual_length"]=float(np.ptp(V[:,2]));placement["actual_width"]=float(np.ptp(V@axis));placement["actual_depth_extent"]=float(np.ptp(V@d))
        after=scan(V);roots=V[(t<.18)&(k<-.25)]
        rootstats=scan(roots) if len(roots) else {"count":0,"p50_distance":None}
        mat=texture(name,rgb,m,O,material);ob=obj_from(name,V,F,np.stack((u,1-t),axis=1),mat,mesh)
        ob["target_length"]=float(top-bot);ob["target_width"]=float(hi-lo)
        parts.append(ob);movable[ob.name]=move
        records[name]={"method":"independent silhouette mesh, continuous ray sampled scalp depth field","native_panel":list(m.shape[::-1]),"working_mask":[4096,4096],"mesh_grid":[144,144],"mask_interpolated":True,"assembly_dimensions":placement,"box":[lo,hi,bot,top],"vertices":len(V),"faces":len(F),"attached_fraction":fraction,"gravity_free_lock":hanging,"surface_hits":int(actual.sum()),"measurement_grid":[G,W],"baseline_grid":[65,65],"horizontal_interval_factor":measurement_factor,"root_distance":rootstats,"collision":{"before":before,"after":after,"field_trials":trials},"depth_inferred":depth}
    panel("fringe","front",region(data,views,"front",.16,0,.84,.65),.014,move=True,attached_all=False,assembled_window=(.16,0,.84,.65))
    panel("sideburn_left","front",region(data,views,"front",0,.36,.34,1),.009,assembled_window=(0,.36,.34,1))
    panel("sideburn_right","front",region(data,views,"front",.66,.36,1,1),.009,assembled_window=(.66,.36,1,1))
    panel("side_lock_left","left90",region(data,views,"left90",.53,.35,1,1),.018,assembled_window=(.53,.35,1,1))
    panel("side_lock_right","right90",region(data,views,"right90",0,.35,.47,1),.018,assembled_window=(0,.35,.47,1))
    panel("rear_hair","back",region(data,views,"back",.05,.35,.95,1),.036,assembled_window=(.02,.42,.98,1))
    panel("braid_left","left90",region(data,views,"left90",.12,.08,.95,.42),.021,attached_all=True)
    panel("braid_right","right90",region(data,views,"right90",.05,.08,.88,.42),.021,attached_all=True)
    rp=Image.open(ROOT/"ribbon_detail.png").convert("RGBA");r=np.asarray(rp).copy();rr,gg,bb=r[:,:,:3].astype(float).transpose(2,0,1)
    navy=(bb>gg*1.08)&(bb>rr*.9)&(rr<130);gold=(rr>bb+25)&(gg>bb+12)&(rr>110)
    near=ndi.binary_dilation(navy,iterations=12);flower=(rr>140)&(gg>135)&(bb>130)&near
    rm=ndi.binary_closing(navy|(gold&near)|flower,iterations=2);r[:,:,3]=rm*255
    rf=O/"p394_ribbon_isolated.png";Image.fromarray(r).save(rf)
    panel("ribbon","back",region(data,views,"back",.24,.20,.76,.56),.012,file=rf,attached_all=True)
    (O/"p394_surface_parts.json").write_text(json.dumps(records,indent=2))
    return parts,movable,records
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
        montage(close,"p395_closeup_review.jpg",cols=2,cell=768)
    finally:scene.render.resolution_x=rx;scene.render.resolution_y=ry
    final_dims={}
    for o in parts:
        if "target_length" not in o:continue
        V=np.array([tuple(v.co) for v in o.data.vertices])
        final_dims[o.name]={"target_length":float(o["target_length"]),"actual_length":float(np.ptp(V[:,2])),"relative_length_error":float(abs(np.ptp(V[:,2])-o["target_length"])/max(.001,o["target_length"]))}
    (O/"p393_hair_iou.json").write_text(json.dumps({"before":initial,"after":scores,"trials":trials,"source":"registered assembled hair images","final_dimensions":final_dims,"quality90":all(v>=.9 for v in scores.values())},indent=2))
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
