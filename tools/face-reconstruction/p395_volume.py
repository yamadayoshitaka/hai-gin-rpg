"""P393 independent reference relief meshes + multi-view crown volume.
No generated radial bundles; head is used only for registration/cavity/placement.
The hidden depth of single-image panels is inferred, not measured.
Runs inside Blender."""
import bpy,bmesh,math,os,json
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw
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
    # Fill padding only from the same part, never from other views or ribbon.
    safe=ndi.binary_erosion(m,iterations=2)
    if safe.sum()<20:safe=m
    ix=ndi.distance_transform_edt(~safe,return_distances=False,return_indices=True)
    arr=rgb[ix[0],ix[1]]
    # Remove residual chroma contamination along antialiased magenta edges.
    r,g,b=arr.astype(float).transpose(2,0,1);bad=(r>g+12)&(b>g+5)&(b>r*.56)
    if bad.any() and (~bad).any():
        j=ndi.distance_transform_edt(bad,return_distances=False,return_indices=True);arr=arr[j[0],j[1]]
    p=O/("p393_tex_"+name+".png");Image.fromarray(arr).resize((1024,1024),Image.Resampling.LANCZOS).save(p)
    mat=material("P393 isolated "+name,(.65,.49,.39));nodes=mat.node_tree.nodes;bs=nodes.get("Principled BSDF")
    tx=nodes.new("ShaderNodeTexImage");tx.image=bpy.data.images.load(str(p.resolve()),check_existing=False);tx.image.pack();tx.interpolation="Linear";nodes.active=tx
    mat.node_tree.links.new(tx.outputs["Color"],bs.inputs["Base Color"]);bs.inputs["Roughness"].default_value=.62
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
    W,H=112,112
    mm=np.asarray(Image.fromarray(m.astype(np.uint8)*255).resize((W,H),Image.Resampling.NEAREST))>127
    mm=np.pad(mm,2);s=ndi.distance_transform_edt(mm)-ndi.distance_transform_edt(~mm)
    # Cross-section depth goes to zero at the original silhouette boundary.
    depth=np.sqrt(np.clip(s/max(1,np.quantile(s[mm],.85)),0,1))*.87+.08
    zz=np.linspace(-1,1,21)
    field=np.minimum(s[:,:,None],(depth[:,:,None]-abs(zz)[None,None,:])*8)
    v,f,_,_=marching_cubes(field.astype(np.float32),0,allow_degenerate=False)
    u=np.clip((v[:,1]-2)/(W-1),0,1);t=np.clip((v[:,0]-2)/(H-1),0,1);q=np.interp(v[:,2],np.arange(len(zz)),zz)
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
    inv=head.matrix_world.inverted()
    for v,q in zip(head.data.vertices,out):v.co=inv@Vector(q)
    head.data.update()
    rec={"method":"feature anchored nonshrinking Taubin mesh smoothing","accepted":accepted,"vertices":len(V),"before_median_laplacian":float(np.median(initial[region])) if region.any() else None,"after_median_laplacian":float(np.median(final[region])) if region.any() else None,"max_displacement":float(np.max(np.linalg.norm(out-V,axis=1))),"feature_hits":{k:len(p) for k,p in pts.items()},"visual_verified":False}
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
        F.append(tuple(off+j for j in (range(N-1,-1,-1) if layer==0 else range(N))))
    for j in range(N):
        k=(j+1)%N;i=(R-1)*N
        F.append((i+j,i+k,size+i+k,size+i+j))
    # Source strand crop, with each longitudinal section of UV running
    # crown-to-hairline. No ribbon/background pixels enter this material.
    cr,cm=clean(Image.open(ROOT/"strand_texture.png").convert("RGBA"))
    mat=texture("scalp_liner",cr,cm,O,material)
    ob=mesh("Character_hair_crown",V,F,mat);normals(ob);uv=ob.data.uv_layers.new(name="Scalp longitudinal UV")
    for p in ob.data.polygons:
        js=[ob.data.loops[li].vertex_index%size%N for li in p.loop_indices];seam=max(js)-min(js)>N/2
        for li,j in zip(p.loop_indices,js):
            v=ob.data.loops[li].vertex_index%size;i=v//N;u=(j+N if seam and j<N/2 else j)/N
            # Repeat only inside same clean texture.
            uv.data[li].uv=(u,1-i/(R-1))
    parts.append(ob);movable[ob.name]=False
    crown_tree=BVHTree.FromPolygons([Vector(v) for v in outer.reshape(-1,3)],[tuple(f) for f in F if all(i<size for i in f)],all_triangles=False)
    records["crown"]={"outer_thickness_min_max":[float(sm.min()),float(sm.max())],"method":"actual full scalp ray surface inner liner; source-supported outer volume","ray_hits":hits,"samples":measured_samples,"baseline_samples":R*N,"measurement_factor":measurement_factor,"mesh_samples":R*N,"hairline_heights":{"front":front_edge,"side":side_edge,"nape":rear_edge},"collision":scan(V),"inner_clearance":.0015}
    (O/"p394_scalp_surface.json").write_text(json.dumps({"anchors":{"forehead":forehead,"eye":eyez,"ear":earz,"chin":chin,"front_edge":front_edge,"side_edge":side_edge,"nape":rear_edge},"circumference_xyz":dense_circumference,"surface_samples":measured_samples,"baseline_samples":R*N,"measurement_factor":measurement_factor,"mesh_samples":R*N,"actual_hit_count":hits,"nape_is_inferred":True,"boundary_method":"registered crown mask continuity and lateral scalp ear guards; hidden roots inferred","ear_upper_surface_proxy":ear_heights,"boundary_z":boundary.tolist(),"source_supported_fraction":float(np.mean(supported)),"rim_thickness":.0007},indent=2))
    # Independent relief contours are curved through the full head surface.
    # Each pixel-space cross section has a real ray-measured depth. Below
    # the attachment band the free locks extend smoothly from their roots.
    # A smooth shared depth field is fitted rather than moving mesh vertices
    # independently, and the same field applies to both sides of the relief.
    def panel(name,n,box,depth,move=True,file=None,attached_all=False):
        rgb,m=clean(Image.open(file or ROOT/("part_"+name+".png")).convert("RGBA"))
        x,y,X,Y=bbox(m);rgb=rgb[y:Y,x:X];m=m[y:Y,x:X]
        q,F=panel_volume(m);lo,hi,bot,top=box
        axis,d=direction(n)
        # Side-view camera direction now follows the actual view calibration
        # (left90 is +X, right90 is -X); never use a hardcoded opposite side.
        # Preserve measured lower endpoints; only ensure roots reach scalp.
        if name=="fringe":top=max(top,front_edge+.025)
        if name.startswith("sideburn"):top=max(top,side_edge+.012)
        if name=="rear_hair":top=max(top,rear_edge+.065)
        if name.startswith("side_lock"):top=max(top,side_edge+.012)
        if name.startswith("braid"):top=max(top,side_edge+.075);bot=max(bot,side_edge-.07)
        assert top>bot+.008,(name,box)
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
        u,t,k=q.T;horiz=lo+(hi-lo)*u;z=top-(top-bot)*t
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
        after=scan(V);roots=V[(t<.18)&(k<-.25)]
        rootstats=scan(roots) if len(roots) else {"count":0,"p50_distance":None}
        mat=texture(name,rgb,m,O,material);ob=obj_from(name,V,F,np.stack((u,1-t),axis=1),mat,mesh)
        parts.append(ob);movable[ob.name]=move
        records[name]={"method":"independent silhouette mesh, continuous ray sampled scalp depth field","native_panel":list(m.shape[::-1]),"box":[lo,hi,bot,top],"vertices":len(V),"faces":len(F),"attached_fraction":fraction,"gravity_free_lock":hanging,"surface_hits":int(actual.sum()),"measurement_grid":[G,W],"baseline_grid":[65,65],"horizontal_interval_factor":measurement_factor,"root_distance":rootstats,"collision":{"before":before,"after":after,"field_trials":trials},"depth_inferred":depth}
    panel("fringe","front",region(data,views,"front",.06,0,.94,.53),.014,move=True,attached_all=False)
    panel("sideburn_left","front",region(data,views,"front",0,.26,.33,1),.009)
    panel("sideburn_right","front",region(data,views,"front",.67,.26,1,1),.009)
    panel("side_lock_left","left90",region(data,views,"left90",.53,.35,1,1),.018)
    panel("side_lock_right","right90",region(data,views,"right90",0,.35,.47,1),.018)
    panel("rear_hair","back",region(data,views,"back",.05,.35,.95,1),.036)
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
    # Actual Blender hair-only silhouettes at the observed calibrated
    # angles; no head visibility can hide missing or excess hair.
    prev={o:o.hide_render for o in scene.objects if o.type=="MESH"};mats={o:list(o.data.materials) for o in parts}
    world=tuple(scene.world.color);white=material("P393 mask white",(1,1,1));black=material("P393 mask black",(0,0,0))
    items=[];scores={}
    try:
        for o in prev:o.hide_render=o not in parts
        for o in parts:
            for i in range(len(o.data.materials)):o.data.materials[i]=black if o.name.endswith("_ribbon") else white
        scene.world.color=(0,0,0)
        for hd in hairdata:
            n=hd["name"];v=views[n];k=1.24*v["h"]/512;sc=hd["scale"];off=hd["offset"]
            af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-off[1])/sc)
            expected=np.asarray(Image.fromarray(hd["clean_mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
            got=np.asarray(render("p393_hair_mask_"+n+".png",hd["angle"],kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
            score=float((got&expected).sum()/max(1,(got|expected).sum()))
            # Render-based bounded whole-assembly translation trial in the
            # horizontal plane is deliberately not accepted unless every
            # available view and collision are checked; report only here.
            diag=np.zeros((512,512,3),np.uint8);diag[got&expected]=[70,220,145];diag[expected&~got]=[255,70,70];diag[got&~expected]=[70,155,255]
            items.append((Image.fromarray(diag),n+" %.1f%%"%(100*score)));scores[n]=score
    finally:
        for o,x in prev.items():o.hide_render=x
        for o,ms in mats.items():
            for i,m in enumerate(ms):o.data.materials[i]=m
        scene.world.color=world
    montage(items,"p393_hair_overlay.jpg",cols=5,cell=300)
    (O/"p393_hair_iou.json").write_text(json.dumps(scores,indent=2));return scores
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
