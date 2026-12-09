"""P484 measured-path hair review, no preset hairstyle geometry.
Manual native-pixel part annotations + sampled source RGB; estimated camera
registration, interpolated guide surfaces and depths, NOT a calibrated scan.
The internal volume is never exported. Each observed part is independently made.
"""
import os,json,math,base64
from pathlib import Path
import bpy,numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import PchipInterpolator
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import tessellate_polygon
from PIL import Image,ImageDraw
O=Path(os.environ["GROOM_OUT"]).resolve();O.mkdir(parents=True,exist_ok=True)
D=json.loads(Path(os.environ["GROOM_ATLAS"]).read_text())
assert D["schema"]=="measured-part-atlas-v1" and D["review_only"]
W,Hpix=D["source_cell"]
A={"revision":"P484","review_only":True,"releaseApproved":False,"quality_pass":False,"completed":False,"geometry_generated":False,"source_sha256":D["source_sha256"],"secondary_sha256":D["secondary_sha256"],"measurement_counts":D["measurement_counts"],"part_results":{},"quality_views":{},"limitations":["Manual pixel annotation with sampled RGB; source views are generated and cameras not calibrated","Estimated world depth from multi-view outline guide and matched tendril views; source dimensions are not measured physical dimensions","Interpolated samples do not increase native image detail","Secondary ten-view masks are low-resolution diagnostic comparisons, not full-res calibrated constraints","No automatic semantic recognition, no physics, no production approval"]}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
save()
bpy.ops.wm.open_mainfile(filepath=os.environ["GROOM_FACE_BLEND"])
scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
skin=bpy.data.objects[os.environ.get("GROOM_SKIN_OBJECT","Character_skin_continuous")]
faceparts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_") and not o.name.startswith("Character_hair_")]
dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
head=np.asarray([tuple(ev.matrix_world@v.co) for v in me.vertices],float)
tree=BVHTree.FromPolygons([Vector(p) for p in head.tolist()],[tuple(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
lo=head.min(0);hi=head.max(0);H=float(hi[2]-lo[2]);assert H>.1
C=(lo+hi)*.5
scale=H/float(D["registration"]["head_height_px"])
Ztop=hi[2]+.035*H
dirs={"front":([0,-1,0],[1,0,0],[0,0,1]),"back":([0,1,0],[-1,0,0],[0,0,1]),"posx":([1,0,0],[0,1,0],[0,0,1]),"negx":([-1,0,0],[0,-1,0],[0,0,1]),"top":([0,0,1],[1,0,0],[0,1,0]),"bottom":([0,0,-1],[1,0,0],[0,-1,0])}
views={}
def poly_mask(poly):
    im=Image.new("1",(W,Hpix));ImageDraw.Draw(im).polygon([tuple(p) for p in poly],fill=1)
    return np.asarray(im,bool)
def unit(a):return a/max(1e-12,np.linalg.norm(a))
def sdf(m):return (ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m)).astype(np.float32)
for n,(d,r,u) in dirs.items():
    d,r,u=map(lambda z:np.array(z,float),(d,r,u));cx,cy=D["registration"][n]
    uc=Ztop if n not in ("top","bottom") else float(C@u)
    v={"d":d,"r":r,"u":u,"cx":cx,"cy":cy,"rc":float(C@r),"uc":uc,"s":scale}
    m=poly_mask(D["body"][n]);v["target"]=m.copy()
    # Fill interior row span ONLY for the hidden volume guide. Front
    # open forehead remains excluded in final visible target, not a cap.
    outer=m.copy()
    for j in range(Hpix):
        x=np.flatnonzero(m[j])
        if len(x):outer[j,x[0]:x[-1]+1]=True
    v["sdf"]=sdf(outer);views[n]=v
def project(v,p):
    return np.column_stack(((p@v["r"]-v["rc"])/v["s"]+v["cx"],v["cy"]+(v["uc"]-p@v["u"])/v["s"]))
def ray_origin(v,xy):
    r=v["rc"]+(xy[0]-v["cx"])*v["s"]
    u=v["uc"]-(xy[1]-v["cy"])*v["s"]
    return Vector(r*v["r"]+u*v["u"]+v["d"]*(float(C@v["d"])+2*H))
def sample(im,xy,cval=-100):
    return ndi.map_coordinates(im,[xy[:,1],xy[:,0]],order=1,prefilter=False,mode="constant",cval=cval)
# Dense physical guide at ~0.6% head-height voxel spacing. It is a
# depth estimate from actual traced outlines, never exported or textured.
step=H/170
gridlo=lo-np.array([.16,.16,.02])*H;gridlo[2]=lo[2]+.16*H
gridhi=hi+np.array([.16,.20,.14])*H
dims=np.ceil((gridhi-gridlo)/step).astype(int)+1
assert np.prod(dims)<18000000
axes=[gridlo[i]+np.arange(dims[i])*step for i in range(3)]
X,Y,Z=np.meshgrid(*axes,indexing="ij")
P=np.column_stack((X.ravel(),Y.ravel(),Z.ravel()))
S={}
for n in ("front","back","posx","negx","top"):
    S[n]=sample(views[n]["sdf"],project(views[n],P)).reshape(tuple(dims))
# Front and back outer views have genuine occlusion differences. Use the
# appropriate visible half and allow a 4-pixel source-registration margin.
w=np.clip((Y-C[1])/(.18*H)+.5,0,1)
fb=(1-w)*S["front"]+w*S["back"]
side=np.minimum(S["posx"],S["negx"])
field=np.minimum(side+4,fb+4)
# The overhead view constrains crown width/depth, not hidden lower knot.
field=np.minimum(field,np.where(Z>lo[2]+.69*H,S["top"]+6,100))
field=ndi.gaussian_filter(field.astype(np.float32),1.5)
assert field.max()>0 and field.min()<0,"measured envelopes do not overlap"
gv,gf,_,_=marching_cubes(field,level=0,spacing=(step,step,step),allow_degenerate=False)
gv+=gridlo;gf=np.asarray(gf,np.int64)
guide=BVHTree.FromPolygons([Vector(p) for p in gv.tolist()],gf.tolist(),all_triangles=True)
A["guide"]={"dimensions":dims.tolist(),"step_over_head_height":step/H,"vertices":len(gv),"triangles":len(gf),"exported":False,"registration_estimated":True}
del X,Y,Z,P,S,field,fb,side
print("P484_GUIDE",A["guide"],flush=True);save()
# Native pixel path resampling: the width is PCHIP interpolation of the
# annotated left/right band widths, not a hard-coded universal thickness.
def path_samples(points):
    a=np.asarray(points,float)
    t=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1))]
    assert np.all(np.diff(t)>0)
    # Subpixel spline geometry, no claim of subpixel observation.
    k=max(24,min(220,int(math.ceil(t[-1]*1.7))))
    return PchipInterpolator(t,a,axis=0)(np.linspace(0,t[-1],k))
lookup={p[0]:p for p in D["parts"]}
# Source-sampled median colours for each bundle with an explicit
# longitudinal microfibre texture; texture itself is procedural.
mats={};rng=np.random.default_rng(483)
tw,th=256,512
u=np.arange(tw)[None,:]/tw;v=np.arange(th)[:,None]/th
warp=u+.004*np.sin(2*np.pi*(v*1.7+u*2))+.0018*np.sin(2*np.pi*(v*4-u*3))
fib=np.zeros((th,tw),np.float32)
for f,amp in [(8,.24),(19,.20),(42,.16),(91,.11)]:
    fib+=amp*np.sin(2*np.pi*f*warp+rng.uniform(0,2*np.pi))
shade=np.clip(.95+.40*fib+.17*np.sin(np.pi*v),.50,1.36)
def material(rgb,region):
    key=(tuple(rgb),region)
    if key in mats:return mats[key]
    m=bpy.data.materials.new("P484_%s_%s"%(region,"_".join(map(str,rgb))));m.use_nodes=True
    nodes=m.node_tree.nodes;links=m.node_tree.links;bs=nodes.get("Principled BSDF")
    linear=np.asarray(rgb,float)/255
    linear=np.where(linear<=.04045,linear/12.92,((linear+.055)/1.055)**2.4)
    m.diffuse_color=(*linear,1.)
    bs.inputs["Roughness"].default_value=.43 if region not in ("ribbon","clasp") else .59
    # A packed raster image exports to ordinary glTF PBR viewers.
    pix=np.clip(np.asarray(rgb,float)[None,None,:]/255*(shade[:,:,None] if region not in ("ribbon","clasp") else np.ones((th,tw,1))),0,1)
    im=bpy.data.images.new(m.name+"_base",width=tw,height=th,alpha=True)
    rgba=np.concatenate((pix,np.ones((th,tw,1))),axis=2).astype(np.float32)
    im.pixels.foreach_set(rgba.ravel());im.update();im.pack()
    uv=nodes.new("ShaderNodeUVMap");uv.uv_map="HairUV"
    tex=nodes.new("ShaderNodeTexImage");tex.image=im;links.new(uv.outputs["UV"],tex.inputs["Vector"]);links.new(tex.outputs["Color"],bs.inputs["Base Color"])
    mats[key]=m
    return m
hair=[];regions={};tracks={};contact_records={}
# Constrain only the scalp-supported portion of each measured lock.
# Free tendrils and raised braid/bun have separate clearances.
def settle(path,width,region):
    p=np.array(path,float,copy=True)
    if region in ("tendril","ribbon","clasp"):return p
    limit={"front":.011,"side":.013,"crown":.012,"rear_crown":.014,"gathered":.020,"braid":.035,"bun":.038,"gap_fill":.009}.get(region,.015)*H
    before=[];after=[];correction=np.zeros_like(p)
    for i,x in enumerate(p):
        h,n,_,ds=tree.find_nearest(Vector(x))
        if h is None:continue
        n=np.array(n);q=np.array(h);signed=float((x-q)@n)
        before.append(signed/H)
        # Thickness clearance, with bounded raised portions.
        target=float(np.clip(signed,max(width[i]*.38,.0015*H),max(limit,width[i]*.55)))
        correction[i]=n*(target-signed)
    correction=ndi.gaussian_filter1d(correction,2.5,axis=0,mode="nearest")
    p+=correction
    for i,x in enumerate(p):
        h,n,_,ds=tree.find_nearest(Vector(x))
        if h is None:continue
        n=np.array(n);signed=float((x-np.array(h))@n)
        minimum=max(width[i]*.38,.0015*H)
        if signed<minimum:p[i]+=n*(minimum-signed);signed=minimum
        after.append(signed/H)
    contact_records.setdefault(region,[]).append({"before_p95":float(np.percentile(before,95)) if before else None,"after_p95":float(np.percentile(after,95)) if after else None,"mean_move_over_H":float(np.linalg.norm(correction,axis=1).mean()/H)})
    return p
def lift(v,q,width,region,phase=0):
    path=[];miss=0;skin_adjusted=0
    for i,(xy,w) in enumerate(zip(q,width)):
        start=ray_origin(v,xy);dr=Vector(-v["d"])
        h,_,_,dg=guide.ray_cast(start,dr,4*H)
        sh,_,_,ds=tree.ray_cast(start,dr,4*H)
        thickness=max(.002*H,w*.32)
        if h is None:
            miss+=1
            if sh is None:
                path.append([np.nan]*3);continue
            # Scalp fallback only where the source trace itself exists.
            h=sh+Vector(v["d"])*(thickness+.006*H)
        p=np.asarray(h,float)-v["d"]*thickness*.42
        if sh is not None:
            min_depth=float(np.dot(sh,v["d"]))+thickness+.001*H
            if np.dot(p,v["d"])<min_depth:
                p+=v["d"]*(min_depth-np.dot(p,v["d"]));skin_adjusted+=1
        if region=="braid":
            # Alternate cross-over depth on the traced crossing path.
            t=i/max(1,len(q)-1)
            p+=v["d"]*(.006*H+.006*H*math.cos(2*np.pi*(2.5*t+phase/3)))
        elif region=="bun":p+=v["d"]*.003*H
        path.append(p)
    p=np.array(path,float);ok=np.isfinite(p).all(1)
    if ok.sum()<len(p)*.70:raise RuntimeError("insufficient supported points for measured "+region)
    for k in range(3):p[:,k]=np.interp(np.arange(len(p)),np.flatnonzero(ok),p[ok,k])
    # Filter depth discontinuities, retaining measured projection coords.
    depth=p@v["d"]
    depth=ndi.gaussian_filter1d(ndi.median_filter(depth,size=5),2.2,mode="nearest")
    p+=v["d"][None,:]*(depth-p@v["d"])[:,None]
    return p,{"guide_miss_points":miss,"skin_depth_adjusted_points":skin_adjusted}
def tendril(name,q,w):
    # Front left is negative X, so use the neg-X profile depth track.
    other=lookup["tendril_R_depth" if name.endswith("_L") else "tendril_L_depth"]
    dv=views[other[1]];pv=views["front"];a=np.asarray(other[3],float)
    # Match by source vertical coordinates, preserving measured S bends
    # in both projections rather than creating a straight falling stick.
    yy=a[:,1];xx=PchipInterpolator(yy,a[:,0],extrapolate=False)(np.clip(q[:,1],yy[0],yy[-1]))
    posx=pv["rc"]+(q[:,0]-pv["cx"])*scale
    posz=pv["uc"]-(q[:,1]-pv["cy"])*scale
    ypos=(dv["rc"]+(xx-dv["cx"])*scale)*dv["r"][1]
    p=np.column_stack((posx,ypos,posz))
    # Preserve the measured x/z; only move the depth out of actual skin.
    for i in range(len(p)):
        sh,_,_,_=tree.ray_cast(ray_origin(pv,q[i,:2]),Vector(-pv["d"]),4*H)
        if sh is not None:
            p[i,1]=min(p[i,1],float(sh.y)-max(w[i]*.35,.002*H))
    return p,{"depth_track":other[0],"guide_miss_points":0,"skin_depth_adjusted_points":0}
def sweep(name,path,width,region,mat,view,nsub=0):
    # Local cross-section frame follows source view and path. The mesh
    # is one rounded tapered lock, not a flat strip or a shared shell.
    P=np.asarray(path,float);N=len(P);R=12 if region!="tendril" else 8
    axes=np.gradient(P,axis=0);axes/=np.maximum(1e-9,np.linalg.norm(axes,axis=1,keepdims=True))
    radial=P-C;radial/=np.maximum(1e-9,np.linalg.norm(radial,axis=1,keepdims=True))
    normal=.72*view["d"][None,:]+.28*radial
    normal-=axes*np.sum(normal*axes,axis=1)[:,None]
    normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1,keepdims=True))
    lateral=np.cross(axes,normal)
    verts=[];faces=[]
    for i,p in enumerate(P):
        t=i/max(1,N-1)
        w=max(.00045*H,float(width[i]))
        # Match observed part width, with small smooth end taper only.
        w*=.24+.76*min(1,t/.055,(1-t)/.12)
        thick=w*(.39 if region in ("braid","bun","gathered") else .55 if region=="gap_fill" else .30 if region=="tendril" else .26)
        for j in range(R):
            a=2*np.pi*j/R
            q=p+lateral[i]*(w*np.cos(a))+normal[i]*(thick*np.sin(a)*(1+.045*np.cos(3*a+1.2*t)))
            verts.append(tuple(q))
    for i in range(N-1):
        for j in range(R):faces.append((i*R+j,i*R+(j+1)%R,(i+1)*R+(j+1)%R,(i+1)*R+j))
    faces.extend([tuple(reversed(range(R))),tuple((N-1)*R+j for j in range(R))])
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();me.materials.append(mat)
    uv=me.uv_layers.new(name="HairUV")
    for f in me.polygons:
        f.use_smooth=True
        rids=[me.loops[k].vertex_index%R for k in f.loop_indices]
        seam=0 in rids and R-1 in rids and len(rids)<=4
        for k in f.loop_indices:
            idx=me.loops[k].vertex_index;ri=idx%R
            uv.data[k].uv=(1. if seam and ri==0 else ri/R,(idx//R)/(N-1))
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);ob["measured_part_region"]=region
    hair.append(ob);regions[region]=regions.get(region,0)+1
    return ob,normal,lateral
# Main measured paths. Width and RGB are specific to each measured band.
# Do not generate an unmeasured generic hairstyle when the atlas is absent.
for name,n,region,pts,rgb in D["parts"]:
    if region=="depth":continue
    q=path_samples(pts);width=np.maximum(.00045*H,q[:,2]*scale*.93)
    try:
        if region=="tendril":path,info=tendril(name,q,width)
        else:path,info=lift(views[n],q[:,:2],width,region,int(name[-1]) if region=="braid" else 0)
    except RuntimeError as e:
        A["part_results"][name]={"region":region,"view":n,"failed":True,"reason":str(e)}
        print("P484_PART_FAILED",name,str(e),flush=True);save();continue
    # Correct the detached guide depth before generating the assembled mesh.
    path=settle(path,width,region)
    tracks[name]=(path.copy(),width.copy(),region,n,rgb)
    mat=material(rgb,region)
    ob,norm,lat=sweep("P484_"+name,path,width,region,mat,views[n])
    # A few rounded sub-locks with continuous measured trajectories and
    # slight crosswise relief, NOT hundreds of identical hair tubes.
    if region in ("front","side","crown","rear_crown","braid","bun","gathered"):
        for j,f in enumerate((-.52,.52)):
            shift=width*f
            sub=path+lat*shift[:,None]+norm*(width*.24)[:,None]
            sweep("P484_"+name+"_detail_"+str(j),sub,width*.20,region,mat,views[n])
    elif region=="tendril":
        for j,f in enumerate((-.42,.42)):
            sub=path+lat*(width*f)[:,None]+norm*(width*.14)[:,None]
            sweep("P484_"+name+"_fine_"+str(j),sub,width*.21,region,mat,views[n])
    reproj=project(views[n],path)
    err=np.linalg.norm(reproj-q[:,:2],axis=1)
    A["part_results"][name]={"view":n,"region":region,"measured_control_points":len(pts),"interpolated_sections":len(q),"source_width_px_min_max":[float(2*q[:,2].min()),float(2*q[:,2].max())],"source_rgb_median":rgb,"primary_reprojection_median_px":float(np.median(err)),**info}
# Connect the measured rear braid ends to side trajectories. The
# correspondence is estimated from the existing side atlas, not an
# independently observed side braid trace. Retain an explicit audit.
A["braid_side_connections"]=[]
braids=[(n,x) for n,x in tracks.items() if x[2]=="braid"]
for name,(path,width,region,n,rgb) in braids:
    for end in (0,-1):
        p=path[end];side="posx" if p[0]>C[0] else "negx"
        candidates=[(k,t) for k,t in tracks.items() if t[2]=="side" and t[3]==side]
        if not candidates:continue
        # Use a rear-reaching side curve near the braid's measured height.
        scored=[]
        for k,(q,w,rg,vn,co) in candidates:
            ix=np.arange(len(q)//3,len(q))
            dist=np.linalg.norm(q[ix]-p,axis=1)
            j=ix[np.argmin(dist)]
            scored.append((float(dist.min()),k,q,j))
        dist,k,q,j=min(scored,key=lambda x:x[0])
        if dist>.30*H:continue
        # Extend from the side curve towards the corresponding rear end.
        # Follow a portion of its measured tangent, then blend to the
        # measured braid endpoint. Never create an independent ring.
        start=max(0,j-max(12,len(q)//3))
        sidepath=q[start:j+1]
        if len(sidepath)<4:continue
        t=np.linspace(0,1,70)
        u=np.linspace(0,1,len(sidepath))
        guidepath=np.column_stack([np.interp(t,u,sidepath[:,i]) for i in range(3)])
        delta=p-guidepath[-1]
        ctr=guidepath+(t**2*(3-2*t))[:,None]*delta
        rad=float(np.clip(width[end],.009*H,.026*H))
        ww=np.full(len(ctr),rad*.64)
        ctr=settle(ctr,ww,"braid")
        # Preserve continuous attachment to the original braid.
        ctr+=(t**5)[:,None]*(p-ctr[-1])
        axes=np.gradient(ctr,axis=0);axes/=np.maximum(1e-9,np.linalg.norm(axes,axis=1,keepdims=True))
        normal=ctr-C;normal-=axes*np.sum(normal*axes,axis=1)[:,None]
        normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1,keepdims=True))
        lateral=np.cross(axes,normal)
        phase=2*np.pi*(1.3*t+int(name[-1])/3)
        envelope=np.sin(np.pi*t)
        ctr+=lateral*(rad*.28*np.sin(phase)*envelope)[:,None]+normal*(rad*.23*np.cos(phase)*envelope)[:,None]
        oname="P484_side_braid_"+name+"_"+side
        sweep(oname,ctr,ww,"braid",material(rgb,"braid"),views[side])
        tracks[oname]=(ctr.copy(),ww.copy(),"braid",side,rgb)
        A["braid_side_connections"].append({"rear":name,"side":side,"source_side_path":k,"estimated_correspondence":True,"endpoint_error_over_H":float(np.linalg.norm(ctr[-1]-p)/H)})
A["scalp_contact"]=contact_records
save()
# Trace the actual ribbon polygon outlines in the rear view. Depth is
# attached to lower bun, from the measured guide at clasp coordinates.
bv=views["back"];ribbon_parts=D.get("ribbon",{})
if ribbon_parts:
    anchor_pixel=np.mean(np.asarray(ribbon_parts["clasp"],float),axis=0)
    h,_,_,_=guide.ray_cast(ray_origin(bv,anchor_pixel),Vector(-bv["d"]),4*H)
    if h is None:
        # Nearest support on the measured lower rear guide; record
        # this as an estimated attachment rather than a successful fit.
        candidates=gv[(gv[:,1]>C[1])&(gv[:,2]<lo[2]+.55*H)]
        if len(candidates)==0:raise RuntimeError("no lower rear guide support for clasp")
        j=int(np.argmin(np.linalg.norm(project(bv,candidates)-anchor_pixel,axis=1)))
        h=candidates[j]
        A["ribbon_attachment_estimated"]=True
    else:A["ribbon_attachment_estimated"]=False
    dep=float(np.dot(h,bv["d"]))+.008*H
    for name,poly in ribbon_parts.items():
        pts=np.asarray(poly,float);vs=[]
        for x,y in pts:
            rr=bv["rc"]+(x-bv["cx"])*scale;uu=bv["uc"]-(y-bv["cy"])*scale
            # Mild folds, keep cloth connected to clasp and actual outline.
            fold=.006*H*math.sin((x-anchor_pixel[0])*.10)
            p=rr*bv["r"]+uu*bv["u"]+(dep+fold)*bv["d"];vs.append(Vector(p))
        tris=tessellate_polygon([vs])
        def vi(p):
            # Blender versions may return polygon vertex indices rather
            # than Vector objects from tessellate_polygon.
            if isinstance(p,(int,np.integer)):
                i=int(p)
                if not 0<=i<len(vs):raise ValueError("invalid ribbon triangle vertex index")
                return i
            return min(range(len(vs)),key=lambda i:(vs[i]-Vector(p)).length_squared)
        fs=[tuple(vi(p) for p in t) for t in tris]
        fs=[t for t in fs if len(set(t))==3]
        if not fs:raise RuntimeError("empty ribbon triangulation: "+name)
        A.setdefault("ribbon_triangulation",{})[name]={"vertices":len(vs),"triangles":len(fs),"return_type":type(tris[0][0]).__name__}
        print("P484_RIBBON_TRIANGULATION",name,A["ribbon_triangulation"][name],flush=True);save()
        me=bpy.data.meshes.new("P484_ribbon_"+name);me.from_pydata([tuple(p) for p in vs],[],fs);me.update()
        region="clasp" if name=="clasp" else "ribbon"
        me.materials.append(material([137,108,62] if region=="clasp" else [41,56,87],region))
        uv=me.uv_layers.new(name="HairUV")
        xmin,ymin=pts.min(0);sz=np.maximum(1,pts.max(0)-pts.min(0))
        for l in me.loops:uv.data[l.index].uv=tuple((pts[l.vertex_index]-[xmin,ymin])/sz)
        ob=bpy.data.objects.new(me.name,me);scene.collection.objects.link(ob)
        bpy.context.view_layer.objects.active=ob
        mod=ob.modifiers.new("Cloth thickness","SOLIDIFY");mod.thickness=.002*H
        bpy.ops.object.modifier_apply(modifier=mod.name)
        hair.append(ob);regions[region]=regions.get(region,0)+1
# Construct visible targets from the original traced body plus front
# hanging paths and ribbon. These are manual masks, not RGB segmentation.
for n,v in views.items():
    im=Image.fromarray(v["target"].astype(np.uint8)*255);draw=ImageDraw.Draw(im)
    for name,pn,region,pts,rgb in D["parts"]:
        if pn!=n or region not in ("tendril","depth"):continue
        q=path_samples(pts)
        for x,y,w in q:draw.ellipse((x-w,y-w,x+w,y+w),fill=255)
    if n=="back":
        for poly in ribbon_parts.values():draw.polygon([tuple(p) for p in poly],fill=255)
    v["target"]=np.asarray(im)>0
# Actual Blender mesh ray evaluation. Native-pixel primary masks are
# used; secondary 32x56 diagnostics explicitly not calibrated.
def hair_bvh():
    hv=[];hf=[]
    for ob in hair:
        off=len(hv);hv.extend([ob.matrix_world@v.co for v in ob.data.vertices]);hf.extend([tuple(off+int(i) for i in f.vertices) for f in ob.data.polygons])
    return BVHTree.FromPolygons(hv,hf)
ht=hair_bvh()
def eval_view(n,v,target,dx=1,dy=1,show_head=True,suffix=""):
    h,w=target.shape;pred=np.zeros_like(target);skin_visible=np.zeros_like(target)
    for j in range(h):
        for i in range(w):
            start=ray_origin(v,(i*dx,j*dy));dr=Vector(-v["d"])
            hit,_,_,dh=ht.ray_cast(start,dr,4*H)
            sh,_,_,ds=tree.ray_cast(start,dr,4*H)
            visible=hit is not None and (not show_head or sh is None or dh<ds)
            pred[j,i]=visible
            skin_visible[j,i]=sh is not None and (hit is None or dh>=ds)
    result={"iou":float((pred&target).sum()/max(1,(pred|target).sum())),"missing_px":int((target&~pred).sum()),"extra_px":int((pred&~target).sum()),"exposed_skin_px":int((target&skin_visible).sum()),"target_px":int(target.sum()),"camera_calibrated":False}
    pic=np.zeros((h,w,3),np.uint8)+35;pic[pred&target]=[160,160,160];pic[target&~pred]=[230,70,55];pic[pred&~target]=[60,145,230];pic[target&skin_visible]=[245,185,35]
    if suffix is not None:Image.fromarray(pic).save(O/(n+"_fit"+suffix+".png"))
    return result
primary=("front","back","posx","negx","top")
# Evaluate assembled primary geometry, including actual exposed scalp,
# before adding any correction. This is not just guide coverage.
def assess(suffix):
    return {n:eval_view(n,views[n],views[n]["target"],show_head=True,suffix=suffix) for n in primary}
def objective(stats):
    return float(np.mean([r["iou"]-.65*r["exposed_skin_px"]/max(1,r["target_px"]) for r in stats.values()]))
A["assembly_before"]=assess("_before")
A["assembly_iterations"]=[]
current=A["assembly_before"]
# Use directions from measured locks, not uniform cap or blind broadening.
source_pts=[];source_tan=[];source_cols=[]
for name,(p,w,region,n,rgb) in tracks.items():
    if region not in ("front","side","crown","rear_crown","gathered","bun"):continue
    t=np.gradient(p,axis=0)
    for j in range(0,len(p),3):
        source_pts.append(p[j]);source_tan.append(unit(t[j]));source_cols.append(rgb)
source_pts=np.asarray(source_pts);source_tan=np.asarray(source_tan);source_cols=np.asarray(source_cols)
assert len(source_pts)>0
kd=cKDTree(source_pts)
# Source evidence for exposed skin only. Front negative evidence is a
# veto on visible face points. Side/back negative evidence is also used
# where the actual scalp is front-facing, not in occluded regions.
def skin_support(p,n):
    yes=0;no=0
    for key in primary:
        v=views[key]
        if np.dot(n,v["d"])<.20:continue
        xy=project(v,p[None])[0]
        ix,iy=np.rint(xy).astype(int)
        if not (0<=ix<W and 0<=iy<Hpix):continue
        sh,_,_,_=tree.ray_cast(ray_origin(v,xy),Vector(-v["d"]),4*H)
        if sh is None or np.linalg.norm(np.asarray(sh)-p)>.025*H:continue
        if v["target"][iy,ix]:yes+=1
        else:
            if key=="front":return False
            no+=1
    return yes>=1 and no==0
def gap_path(seed,sign):
    q=np.asarray(seed,float);out=[q]
    for _ in range(22):
        hit,no,_,_=tree.find_nearest(Vector(q))
        if hit is None:break
        h=np.asarray(hit);n=np.asarray(no)
        if not skin_support(h,n):break
        dist,ix=kd.query(h,k=min(5,len(source_pts)))
        ix=np.atleast_1d(ix);dist=np.atleast_1d(dist)
        if dist[0]>.11*H:break
        t=source_tan[ix].copy()
        if len(out)>1:
            ref=unit(out[-1]-out[-2])
        else:ref=source_tan[ix[0]]*sign
        t*=np.where(t@ref>=0,1.,-1.)[:,None]
        tangent=np.average(t,axis=0,weights=1/np.maximum(dist,.003*H))
        tangent-=n*np.dot(n,tangent)
        if np.linalg.norm(tangent)<1e-6:break
        trial=h+unit(tangent)*.0045*H
        sh,sn,_,_=tree.find_nearest(Vector(trial))
        if sh is None:break
        q=np.asarray(sh)
        if not skin_support(q,np.asarray(sn)):break
        if np.linalg.norm(q-out[-1])<.0015*H:break
        out.append(q)
    return out
def seeds():
    out=[]
    for key in primary:
        v=views[key]
        # Interior of the traced hair mask. Don't fill boundary ambiguity.
        target=ndi.binary_erosion(v["target"],iterations=2)
        yy,xx=np.where(target)
        for y,x in zip(yy,xx):
            if x%4 or y%4:continue
            start=ray_origin(v,(x,y));dr=Vector(-v["d"])
            sh,sn,_,ds=tree.ray_cast(start,dr,4*H)
            if sh is None:continue
            hit,_,_,dh=ht.ray_cast(start,dr,4*H)
            if hit is not None and dh<ds:continue
            p=np.asarray(sh);n=np.asarray(sn)
            if skin_support(p,n):out.append(p)
    return np.asarray(out,float).reshape(-1,3)
for rnd in range(3):
    cand=seeds()
    if not len(cand):break
    # Prioritize larger exposed clusters rather than repeating one area.
    rng.shuffle(cand)
    previous=len(hair);added_centres=[]
    for p in cand:
        if len(hair)-previous>=85:break
        if added_centres and np.min(np.linalg.norm(np.concatenate(added_centres)-p,axis=1))<.007*H:continue
        dist,ix=kd.query(p)
        if dist>.11*H:continue
        left=gap_path(p,-1);right=gap_path(p,1)
        path=np.asarray(left[:0:-1]+right,float)
        if len(path)<9:continue
        # Every correction is a continuous small lock on supported skin.
        # No invisible hull or skin-coloured cap is ever exported.
        width=np.full(len(path),.0078*H)
        adjusted=[]
        for q in path:
            sh,no,_,_=tree.find_nearest(Vector(q))
            adjusted.append(np.asarray(sh)+np.asarray(no)*(.0050*H) if sh is not None else q)
        path=np.asarray(adjusted)
        # Orient the UV sweep using the locally observed normal.
        sh,no,_,_=tree.find_nearest(Vector(path[len(path)//2]))
        v={"d":np.asarray(no) if no is not None else np.array([0,0,1.])}
        rgb=source_cols[ix].astype(int).tolist()
        sweep("P484_gap_%d_%03d"%(rnd,len(hair)-previous),path,width,"gap_fill",material(rgb,"gap_fill"),v)
        added_centres.append(path)
    if len(hair)==previous:break
    ht=hair_bvh();after=assess(None)
    # Roll back any batch that does not improve actual exposed-skin /
    # silhouette objective or visibly spills across the front outline.
    old_score=objective(current);new_score=objective(after)
    accept=new_score>old_score+.0003 and after["front"]["extra_px"]<=current["front"]["extra_px"]+max(6,int(.01*current["front"]["target_px"])) and sum(r["exposed_skin_px"] for r in after.values())<sum(r["exposed_skin_px"] for r in current.values())
    count=len(hair)-previous
    A["assembly_iterations"].append({"round":rnd+1,"candidate_seeds":len(cand),"new_locks":count,"accepted":bool(accept),"score_before":old_score,"score_candidate":new_score,"candidate_stats":after})
    if accept:current=after
    else:
        for ob in hair[previous:]:bpy.data.objects.remove(ob,do_unlink=True)
        del hair[previous:];regions["gap_fill"]-=count
        ht=hair_bvh()
    print("P484_ASSEMBLY_ROUND",rnd+1,"added",count,"accepted",accept,flush=True);save()
    if not accept:break
A["assembly_after"]=current
A["remaining_exposed_skin_px"]={n:r["exposed_skin_px"] for n,r in current.items()}
A["assembly_objective_before"]=objective(A["assembly_before"])
A["assembly_objective_after"]=objective(current)
for n,v in views.items():
    A["quality_views"][n]=eval_view(n,v,v["target"],show_head=n not in ("top","bottom"))
    print("P484_FIT",n,A["quality_views"][n],flush=True);save()
# Secondary views: independent 10-image silhouette comparison at
# the previously available 32x56 measurement resolution, no claim of
# high-accuracy 10-view depth registration.
Q=json.loads(Path(os.environ["GROOM_MASKS"]).read_text());assert Q["source_sha256"]==D["secondary_sha256"]
names=["front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom"]
A["secondary_quality_views"]={}
for k,n in enumerate(names):
    if k<8:
        a=k*np.pi/4;d=np.array([-np.sin(a),-np.cos(a),0.]);r=np.array([np.cos(a),-np.sin(a),0.]);u=np.array([0.,0.,1.])
    else:d=np.array([0.,0.,1. if n=="top" else -1.]);r=np.array([1.,0.,0.]);u=np.array([0.,1. if n=="top" else -1.,0.])
    m=np.unpackbits(np.frombuffer(base64.b64decode(Q["masks"][n]),np.uint8)).reshape(56,32).astype(bool)
    if n=="right":m=m[:,::-1].copy()
    yy,xx=np.where(m)
    # Fit bounding box against model upper skull at that direction.
    skull=head[head[:,2]>lo[2]+.55*H];pr=skull@r
    sc=float((np.quantile(pr,.995)-np.quantile(pr,.005))*1.10/max(1,xx.max()-xx.min()))
    sy=sc*6.25/(Q["panel_inner_widths"][k]/32.)
    uc=Ztop;cy=float(yy.min())
    if k>=8:
        pu=skull@u;uc=float(pu.max()+.025*H)
        sy=float((pu.max()-pu.min())*1.12/max(1,yy.max()-yy.min()))
    # eval_view supports distinct y scale via a small separate function.
    pred=np.zeros_like(m)
    for j in range(56):
        for i in range(32):
            rr=float(C@r)+(i-(xx.min()+xx.max())*.5)*sc;uu=uc-(j-cy)*sy
            p=Vector(rr*r+uu*u+d*(float(C@d)+2*H));dr=Vector(-d)
            hit,_,_,dh=ht.ray_cast(p,dr,4*H)
            if hit is None:continue
            sh,_,_,ds=tree.ray_cast(p,dr,4*H)
            pred[j,i]=sh is None or dh<ds
    A["secondary_quality_views"][n]={"iou_uncalibrated":float((pred&m).sum()/max(1,(pred|m).sum())),"missing_px":int((m&~pred).sum()),"extra_px":int((pred&~m).sum())}
# Remove everything except the matching original face and measured parts.
for ob in list(scene.objects):
    if ob.type=="MESH" and ob not in faceparts+hair:bpy.data.objects.remove(ob,do_unlink=True)
bpy.ops.object.select_all(action="DESELECT")
for ob in faceparts+hair:ob.hide_set(False);ob.hide_render=False;ob.select_set(True)
bpy.context.view_layer.objects.active=skin
A.update({"geometry_generated":True,"hair_components":len(hair),"regions":regions,"whole_head_shell_exported":False,"quality_pass":False,"source_rgb_sampled":True,"source_texture_used":False})
save()
bpy.ops.export_scene.gltf(filepath=str(O/"P484_assembled_review.glb"),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
A["geometry_review_pass"]=bool(all(r["iou"]>=.90 and r["exposed_skin_px"]/max(1,r["target_px"])<=.01 for r in A["assembly_after"].values()))
A["completed"]=True;A["failed_parts"]=[n for n,p in A["part_results"].items() if p.get("failed")];save();print("P484_REVIEW_COMPLETE",len(hair),"failed_parts",A["failed_parts"],flush=True)
if A["failed_parts"] or not A["geometry_review_pass"]:raise RuntimeError("Review GLB exported; part support or assembly coverage gate failed.")
