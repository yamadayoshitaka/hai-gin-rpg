"""P488 measured-path hair review, no preset hairstyle geometry.
Manual native-pixel part annotations + sampled source RGB; estimated camera
registration, interpolated guide surfaces and depths, NOT a calibrated scan.
The internal volume is never exported. Each observed part is independently made.
"""
import os,json,math,base64,zlib,hashlib,io,tempfile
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
E=json.loads(Path(os.environ["GROOM_EDGES"]).read_text())
assert E["schema"]=="three-line-offsets-v1"
D["parts"]+=E["added_parts"]
F=json.loads(Path(os.environ["GROOM_DENSE"]).read_text())
assert F["schema"]=="p487-dense-rgb-review-v1" and F["stations"]==130
source_bytes=base64.b64decode(Path(os.environ["GROOM_SOURCE"]).read_text())
assert hashlib.sha256(source_bytes).hexdigest()==F["source_sha256"],"source PNG hash mismatch"
source=np.asarray(Image.open(io.BytesIO(source_bytes)).convert("RGB"))
assert tuple(source.shape[:2][::-1])==tuple(F["source_size"])
raw=np.frombuffer(zlib.decompress(base64.b64decode(F["offsets_zlib_b64"])),np.int8).reshape(len(F["order"]),F["stations"],3).astype(float)*F["offset_unit_px"]
valid=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(F["valid_bits_zlib_b64"])),np.uint8))[:len(F["order"])*F["stations"]].reshape(len(F["order"]),F["stations"]).astype(bool)
edge_data=dict(zip(F["order"],raw));edge_valid=dict(zip(F["order"],valid))
assert set(edge_data)=={p[0] for p in D["parts"]}
assert np.all(raw[:,:,0]<raw[:,:,1]) and np.all(raw[:,:,1]<raw[:,:,2])
mh,mw=F["mask_shape"];nmask=len(F["mask_order"])
fg=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(F["masks_zlib_b64"])),np.uint8))[:nmask*mh*mw].reshape(nmask,mh,mw).astype(bool)
old_source_masks={k:fg[i,:Hpix,:W] for i,k in enumerate(F["mask_order"])}
source_panels={k:source[:Hpix,i*W:(i+1)*W] for i,k in enumerate(F["mask_order"])}
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from p488_source_segmentation import segment,synthetic_test
synthetic_test()
source_masks={};accessory_masks={};neutral_masks={}
for k,panel in source_panels.items():
    m,a,b=segment(panel)
    # Gold clasp candidate from the annotated rear clasp footprint,
    # only where the source image is foreground. Its precise shape is
    # not automatically identified.
    if k=="back" and D.get("ribbon",{}).get("clasp"):
        im=Image.new("1",(W,Hpix));ImageDraw.Draw(im).polygon([tuple(p) for p in D["ribbon"]["clasp"]],fill=1)
        clasp=np.asarray(im,bool)&m
        m=m&~clasp;a=a|clasp
    source_masks[k]=m;accessory_masks[k]=a;neutral_masks[k]=b
    assert not np.any(m&a) and not np.any(m&b)
    Image.fromarray(np.uint8(m)*255).save(O/(k+"_hair_mask.png"))
    Image.fromarray(np.uint8(a)*255).save(O/(k+"_accessory_mask.png"))
    img=panel.copy();img[~(m|a)]=[35,35,35];img[a]=[40,110,220]
    Image.fromarray(img).save(O/(k+"_segmented_source.png"))
# A negative-space probe at the centre of this source's open front.
# This is a review input assertion, not a universal hairstyle rule.
front_probe=(source_panels["front"].shape[0]*120//264,W//2)
if os.environ.get("CHARACTER")=="lucia":
    assert neutral_masks["front"][front_probe] and not source_masks["front"][front_probe],"front open space incorrectly labelled hair"

A={"revision":"P488","review_only":True,"releaseApproved":False,"quality_pass":False,"completed":False,"geometry_generated":False,"source_sha256":D["source_sha256"],"secondary_sha256":D["secondary_sha256"],"measurement_counts":D["measurement_counts"],"part_results":{},"quality_views":{},"limitations":["Manual pixel annotation with sampled RGB; source views are generated and cameras not calibrated","Estimated world depth from multi-view outline guide and matched tendril views; source dimensions are not measured physical dimensions","Interpolated samples do not increase native image detail","Secondary ten-view masks are low-resolution diagnostic comparisons, not full-res calibrated constraints","No automatic semantic recognition, no physics, no production approval"]}
A["segmentation"]={k:{"old_foreground_px":int(old_source_masks[k].sum()),"hair_px":int(source_masks[k].sum()),"accessory_candidate_px":int(accessory_masks[k].sum()),"neutral_background_px":int(neutral_masks[k].sum()),"hair_on_neutral_background_px":int((source_masks[k]&neutral_masks[k]).sum())} for k in source_panels}
A["segmentation_method"]="local neutral background plane + RGB evidence; no hole filling; blue and annotated clasp separated"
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
    m=poly_mask(D["body"][n]);v["target"]=m.copy();v["source_mask"]=source_masks[n];v["source_sdf"]=sdf(source_masks[n])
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
print("P488_GUIDE",A["guide"],flush=True);save()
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
tw,th=512,1024
u=np.arange(tw)[None,:]/tw;v=np.arange(th)[:,None]/th
warp=u+.004*np.sin(2*np.pi*(v*1.7+u*2))+.0018*np.sin(2*np.pi*(v*4-u*3))
fib=np.zeros((th,tw),np.float32)
for f,amp in [(8,.24),(19,.20),(42,.16),(91,.11)]:
    fib+=amp*np.sin(2*np.pi*f*warp+rng.uniform(0,2*np.pi))
shade=np.clip(.93+.26*fib+.10*np.sin(np.pi*v),.65,1.20)
def material(rgb,region):
    if region not in ("ribbon","clasp"):
        rgb=np.rint(.62*np.asarray(rgb)+.38*np.array([130,122,118])).astype(int).tolist()
    key=(tuple(rgb),region)
    if key in mats:return mats[key]
    m=bpy.data.materials.new("P488_%s_%s"%(region,"_".join(map(str,rgb))));m.use_nodes=True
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
# Use a smooth radial scalp proxy for the primary grooming directions.
# Nearest raw triangles around the ear/face caused abrupt direction flips.
GC=np.array([C[0],C[1],lo[2]+.69*H])
nt,na=96,144
R=np.zeros((nt,na),float)
for j,p in enumerate(np.linspace(0,np.pi,nt)):
    for k,a in enumerate(np.arange(na)*2*np.pi/na):
        d=np.array([np.sin(p)*np.cos(a),np.sin(p)*np.sin(a),np.cos(p)])
        sh,_,_,_=tree.ray_cast(Vector(GC+d*2*H),Vector(-d),4*H)
        R[j,k]=max(.045*H,float((np.asarray(sh)-GC)@d)) if sh is not None else .12*H
R=ndi.gaussian_filter(R,(2.0,2.4),mode=("nearest","wrap"))
def proxy(p):
    d=unit(np.asarray(p)-GC)
    theta=np.arccos(np.clip(d[2],-1,1));az=np.arctan2(d[1],d[0])%(2*np.pi)
    r=float(ndi.map_coordinates(R,[[theta/np.pi*(nt-1)],[az/(2*np.pi)*na]],order=1,mode="grid-wrap")[0])
    return GC+d*r,d
def settle(path,width,region):
    p=np.array(path,float,copy=True)
    if region in ("tendril","ribbon","clasp"):return p
    before=[];after=[]
    # Smooth surface depth, then smooth the entire curve (not just a
    # scalar displacement). Retain different relief for braid and bun.
    raised={"braid":.017,"bun":.020,"gathered":.012}.get(region,.005)
    for i,x in enumerate(p):
        q,n=proxy(x);old=float((x-q)@n)
        before.append(old/H)
        floor=max(width[i]*.28,.002*H)
        offset=float(np.clip(old,floor,floor+raised*H))
        p[i]=q+n*offset
        after.append(offset/H)
    p=ndi.gaussian_filter1d(p,4.0,axis=0,mode="nearest")
    contact_records.setdefault(region,[]).append({"before_p95_proxy":float(np.percentile(before,95)),"after_p95_proxy":float(np.percentile(after,95))})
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
def sweep(name,path,width,region,mat,view,nsub=0,edge_profile=None):
    # Local cross-section frame follows source view and path. The mesh
    # is one rounded tapered lock, not a flat strip or a shared shell.
    P=ndi.gaussian_filter1d(np.asarray(path,float),2.0,axis=0,mode="nearest");N=len(P);R=12 if region!="tendril" else 8
    axes=np.gradient(P,axis=0);axes/=np.maximum(1e-9,np.linalg.norm(axes,axis=1,keepdims=True))
    radial=P-C;radial/=np.maximum(1e-9,np.linalg.norm(radial,axis=1,keepdims=True))
    normal=.38*view["d"][None,:]+.62*radial
    normal-=axes*np.sum(normal*axes,axis=1)[:,None]
    normal/=np.maximum(1e-9,np.linalg.norm(normal,axis=1,keepdims=True))
    for i in range(1,len(normal)):
        if normal[i]@normal[i-1]<0:normal[i]*=-1
    lateral=np.cross(axes,normal)
    if edge_profile is not None:
        leftw,rightw,edge_direction=edge_profile
        # Align each asymmetric section to the observed transverse image
        # direction, retaining a continuous 3D frame perpendicular to flow.
        edge_direction=edge_direction-axes*np.sum(edge_direction*axes,axis=1)[:,None]
        length=np.linalg.norm(edge_direction,axis=1)
        good=length>1e-7
        ed=edge_direction/np.maximum(length[:,None],1e-9)
        ed[~good]=lateral[~good]
        lateral*=np.where(np.sum(lateral*ed,axis=1)<0,-1.,1.)[:,None]
        lateral=.70*lateral+.30*ed
        lateral/=np.maximum(np.linalg.norm(lateral,axis=1,keepdims=True),1e-9)
        nn=np.cross(lateral,axes)
        nn*=np.where(np.sum(nn*normal,axis=1)<0,-1.,1.)[:,None]
        normal=nn
    verts=[];faces=[]
    for i,p in enumerate(P):
        t=i/max(1,N-1)
        w=max(.00045*H,float(width[i]))
        # Match observed part width, with small smooth end taper only.
        if edge_profile is None:w*=.40+.60*min(1,t/.055,(1-t)/.12)
        thick=w*(.39 if region in ("braid","bun","gathered") else .55 if region=="gap_fill" else .30 if region=="tendril" else .26)
        for j in range(R):
            a=2*np.pi*j/R
            ca=np.cos(a)
            side_width=w if edge_profile is None else (rightw[i] if ca>=0 else leftw[i])
            q=p+lateral[i]*(side_width*ca)+normal[i]*(thick*np.sin(a)*(1+.025*np.cos(3*a+1.2*t)))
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
# Exact native RGB verified above. Independent dense boundary candidates,
# with explicit unreliable sections. No claim of semantic segmentation.
A["three_line_measurements"]={"paths":len(edge_data),"stations_per_path":130,"stations_total":int(valid.size),"supported_count":int(valid.sum()),"low_confidence_count":int(valid.size-valid.sum()),"source_crop_sha256":F["source_sha256"],"source_rgb_hash_verified":True,"depth_calibrated":False}
A["source_measurement_limits"]=F["limitations"]
def measured_lines(name,pts):
    a=np.asarray(pts,float)
    arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a[:,:2],axis=0),axis=1))]
    # Reproduce the native-image measurement seed exactly (13 stations).
    seed=np.round(PchipInterpolator(arc,a[:,:2],axis=0)(np.linspace(0,arc[-1],13)),3)
    xy=PchipInterpolator(np.linspace(0,1,13),seed,axis=0)(np.linspace(0,1,130))
    der=np.gradient(xy,axis=0);der/=np.maximum(np.linalg.norm(der,axis=1,keepdims=True),1e-9)
    no=np.column_stack((-der[:,1],der[:,0]))
    off=edge_data[name].copy()
    supported=edge_valid[name]
    # Short weak spans use their measured neighbors, not an unrelated
    # boundary. Long unsupported stretches are kept only as review.
    labels,n=ndi.label(~supported)
    repaired=0
    for j in range(1,n+1):
        ids=np.flatnonzero(labels==j)
        if len(ids)<=8 and ids[0]>0 and ids[-1]<129:
            for k in range(3):off[ids,k]=np.interp(ids,[ids[0]-1,ids[-1]+1],[off[ids[0]-1,k],off[ids[-1]+1,k]])
            repaired+=len(ids)
    off=ndi.gaussian_filter1d(off,2.0,axis=0,mode="nearest")
    off[:,0]=np.minimum(off[:,0],off[:,1]-.55);off[:,2]=np.maximum(off[:,2],off[:,1]+.55)
    # Re-evaluate all 130 transverse sections against the corrected
    # source hair mask. Clip to a contiguous foreground interval, not
    # an arbitrary expansion or the old filled foreground.
    vn=next(p[1] for p in D["parts"] if p[0]==name)
    offsets=np.arange(-25.,25.01,.5)
    samples=xy[:,None,:]+no[:,None,:]*offsets[None,:,None]
    is_hair=ndi.map_coordinates(source_masks[vn].astype(float),[samples[:,:,1],samples[:,:,0]],order=0,mode="constant",cval=0)>.5
    chosen=np.zeros(len(xy),bool);shifted=0
    for i,row in enumerate(is_hair):
        lab,nlab=ndi.label(row)
        choices=[]
        for j in range(1,nlab+1):
            ids=np.flatnonzero(lab==j)
            if len(ids)<3:continue
            left,right=offsets[ids[[0,-1]]]
            gap=max(left-off[i,1],off[i,1]-right,0.)
            if gap>3.:continue
            # Preserve the original local identity: do not jump to a
            # different foreground band far from the measured centre.
            l=max(left,off[i,0]);r=min(right,off[i,2])
            if r-l<1.:continue
            c=float(np.clip(off[i,1],l+.5,r-.5))
            choices.append((gap+abs(c-off[i,1])*.5,-(r-l),l,c,r))
        if not choices:continue
        _,_,l,c,r=min(choices)
        shifted+=int(np.max(np.abs(off[i]-[l,c,r]))>.49)
        off[i]=[l,c,r];chosen[i]=True
    A.setdefault("corrected_sections",{})[name]={"supported":int(chosen.sum()),"total":len(chosen),"clipped_or_shifted":shifted}
    # Keep only contiguous observed sections. No unsupported internal
    # stretches are bridged or extrapolated into background.
    labels,nlab=ndi.label(chosen)
    if not nlab:raise RuntimeError("no source-supported rail: "+name)
    sizes=np.bincount(labels);sizes[0]=0
    ids=np.flatnonzero(labels==sizes.argmax())
    if len(ids)<max(12,int(.55*len(xy))):raise RuntimeError("source rail fragmented: "+name)
    A["corrected_sections"][name]["retained"]=len(ids)
    xy=xy[ids];no=no[ids];off=off[ids]
    center=xy+no*off[:,1,None];L=xy+no*off[:,0,None];R=xy+no*off[:,2,None]
    return center,L,R,repaired
def unproject(v,xy,depth):
    return (v["rc"]+(xy[:,0]-v["cx"])*scale)[:,None]*v["r"]+(v["uc"]-(xy[:,1]-v["cy"])*scale)[:,None]*v["u"]+depth[:,None]*v["d"]
def depth_hits(v,xy):
    sh=np.full(len(xy),np.nan);gh=sh.copy()
    for i,q in enumerate(xy):
        p=ray_origin(v,q);dr=Vector(-v["d"])
        x,_,_,_=tree.ray_cast(p,dr,4*H)
        y,_,_,_=guide.ray_cast(p,dr,4*H)
        if x is not None:sh[i]=np.asarray(x)@v["d"]
        if y is not None:gh[i]=np.asarray(y)@v["d"]
    return sh,gh
def fill_nan(x):
    ok=np.isfinite(x)
    if ok.sum()<max(6,len(x)*.40):raise RuntimeError("insufficient depth support")
    return np.interp(np.arange(len(x)),np.flatnonzero(ok),x[ok])
def solve_depth(v,xy,width,region,prior=None):
    sh,gh=depth_hits(v,xy)
    thick=np.maximum(.0007*H,width*(.28 if region in ("braid","bun","gathered") else .22))
    raised={"braid":.012,"bun":.018,"gathered":.009}.get(region,.004)*H
    preferred=np.where(np.isfinite(sh),sh+thick+.002*H+raised,gh-thick*.35)
    if prior is not None:preferred=np.asarray(prior)@v["d"]
    supported=np.isfinite(preferred)
    preferred=ndi.gaussian_filter1d(fill_nan(preferred),2.0,mode="nearest")
    lower=np.where(np.isfinite(sh),sh+thick+.001*H,-np.inf)
    preferred=np.maximum(preferred,lower)
    # Each candidate is on the SAME image ray. It cannot slide the
    # measured center onto the neighboring lock in the source view.
    candidates=preferred[:,None]+H*np.linspace(-.028,.040,15)[None,:]
    candidates=np.maximum(candidates,lower[:,None])
    N,K=candidates.shape
    pts=unproject(v,np.repeat(xy,K,axis=0),candidates.ravel()).reshape(N,K,3)
    score=((candidates-preferred[:,None])/(.017*H))**2
    for key,vv in views.items():
        if key=="bottom" or vv is v:continue
        flat=pts.reshape(-1,3);xy2=project(vv,flat)
        # Other-view foreground is soft evidence only because independent
        # generated views do not constitute calibrated photogrammetry.
        sdfv=sample(vv["source_sdf"],xy2).reshape(N,K)
        rad=flat-GC;rad/=np.maximum(1e-9,np.linalg.norm(rad,axis=1,keepdims=True))
        facing=(rad@vv["d"]).reshape(N,K)
        score+=np.maximum(0,-sdfv-2.)**2*.025*np.clip((facing-.08)/.45,0,1)
    dp=score[0];back=[]
    for i in range(1,N):
        prev=candidates[i-1];now=candidates[i]
        base_delta=preferred[i]-preferred[i-1]
        tr=((now[:,None]-prev[None,:]-base_delta)/(.006*H))**2*.20
        q=tr+dp[None,:];idx=np.argmin(q,axis=1)
        dp=score[i]+q[np.arange(K),idx];back.append(idx)
    j=int(np.argmin(dp));ids=[j]
    for row in reversed(back):j=int(row[j]);ids.append(j)
    ids=np.array(ids[::-1])
    depth=candidates[np.arange(N),ids]
    depth=ndi.gaussian_filter1d(depth,1.7,mode="nearest")
    depth=np.maximum(depth,lower)
    return depth,thick,{"depth_supported_count":int(supported.sum()),"source_ray_constraint":True,"depth_adjustment_median_over_H":float(np.median(np.abs(depth-preferred))/H)}
def edge_depth(v,xy,center_depth,width):
    sh,gh=depth_hits(v,xy)
    # Avoid jagged nearest-neighbor depth jumps across an individual
    # measured lock. Edges may be lower than the central hair ridge.
    desired=np.where(np.isfinite(sh),sh+.0015*H,np.where(np.isfinite(gh),gh,center_depth))
    depth=center_depth+np.clip(desired-center_depth,-width*.85,width*.50)
    depth=ndi.gaussian_filter1d(depth,2.,mode="nearest")
    depth=np.maximum(depth,np.where(np.isfinite(sh),sh+.001*H,-np.inf))
    return depth
texdir=Path(tempfile.mkdtemp(prefix="p487_tex_"))
def source_material(name,v,center,L,R):
    # Bake real source pixels across every measured section, with UV
    # aligned to the cross section. The hidden side reuses the visible
    # samples with mild darkening; this is not observed backside color.
    panel=source_panels[v];N=len(center);tw,th=128,256
    t=np.linspace(0,1,th)
    def res(p):return np.column_stack([np.interp(t,np.linspace(0,1,N),p[:,i]) for i in range(2)])
    c,l,r=map(res,(center,L,R))
    ca=np.cos(np.arange(tw)*2*np.pi/tw);sa=np.sin(np.arange(tw)*2*np.pi/tw)
    xy=c[:,None,:]+np.where(ca[None,:,None]>=0,(r-c)[:,None,:],(c-l)[:,None,:])*ca[None,:,None]
    pix=np.stack([ndi.map_coordinates(panel[:,:,k].astype(float),[xy[:,:,1],xy[:,:,0]],order=1,mode="nearest") for k in range(3)],axis=-1)
    # Guard source-background color bleeding at uncertain outer edges.
    # Blend toward nearby interior samples only when outside the mask.
    good=ndi.map_coordinates(source_masks[v].astype(float),[xy[:,:,1],xy[:,:,0]],order=0,mode="nearest")>.5
    ccol=np.stack([ndi.map_coordinates(panel[:,:,k].astype(float),[c[:,1],c[:,0]],order=1,mode="nearest") for k in range(3)],axis=-1)
    pix=np.where(good[:,:,None],pix,ccol[:,None,:])
    pix*=np.where(sa>=0,1.,.87)[None,:,None]
    pix=np.uint8(np.clip(pix,0,255))
    path=texdir/(name+".png");Image.fromarray(pix[::-1]).save(path)
    im=bpy.data.images.load(str(path));im.pack()
    m=bpy.data.materials.new("P488_RGB_"+name);m.use_nodes=True
    nodes=m.node_tree.nodes;links=m.node_tree.links;bs=nodes.get("Principled BSDF")
    bs.inputs["Roughness"].default_value=.47
    uv=nodes.new("ShaderNodeUVMap");uv.uv_map="HairUV";node=nodes.new("ShaderNodeTexImage");node.image=im
    links.new(uv.outputs["UV"],node.inputs["Vector"]);links.new(node.outputs["Color"],bs.inputs["Base Color"])
    return m
def rails_mesh(name,c,l,r,thick,v,region,mat):
    N=len(c);K=16;verts=[];faces=[]
    for i in range(N):
        for j in range(K):
            a=2*np.pi*j/K;co=np.cos(a)
            lat=(r[i]-c[i]) if co>=0 else (c[i]-l[i])
            # Asymmetric rails follow the source image, and only the
            # thickness is estimated along its view direction.
            p=c[i]+lat*co+v["d"]*(thick[i]*np.sin(a))
            verts.append(tuple(p))
    for i in range(N-1):
        for j in range(K):faces.append((i*K+j,i*K+(j+1)%K,(i+1)*K+(j+1)%K,(i+1)*K+j))
    faces.extend([tuple(reversed(range(K))),tuple((N-1)*K+j for j in range(K))])
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update();me.materials.append(mat)
    uv=me.uv_layers.new(name="HairUV")
    for f in me.polygons:
        f.use_smooth=True;ids=[me.loops[k].vertex_index%K for k in f.loop_indices]
        seam=0 in ids and K-1 in ids and len(ids)<=4
        for k in f.loop_indices:
            i=me.loops[k].vertex_index;uv.data[k].uv=(1. if seam and i%K==0 else (i%K)/K,(i//K)/(N-1))
    import bmesh
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);scene.collection.objects.link(ob);ob["measured_part_region"]=region
    hair.append(ob);regions[region]=regions.get(region,0)+1
    return ob,np.asarray(verts),faces
# Render each lock's own mesh projection against its observed boundary.
# This is a projection check, not a proof of true 3D correspondence.
def part_projection(v,verts,faces,L,R):
    expected=Image.new("1",(W,Hpix));draw=ImageDraw.Draw(expected)
    draw.polygon([tuple(p) for p in np.r_[L,R[::-1]]],fill=1)
    mask=np.asarray(expected,bool)
    pix=project(v,verts)
    pred=Image.new("1",(W,Hpix));draw=ImageDraw.Draw(pred)
    for f in faces:draw.polygon([tuple(pix[i]) for i in f],fill=1)
    out=np.asarray(pred,bool)
    return float((mask&out).sum()/max(1,(mask|out).sum()))
for name,n,region,pts,rgb in D["parts"]:
    if region=="depth":
        try:q,l,r,_=measured_lines(name,pts)
        except RuntimeError as e:
            A["part_results"][name]={"region":region,"view":n,"failed":True,"reason":str(e)}
            continue
        old=np.asarray(pts,float);yy=old[:,1]
        order=np.argsort(q[:,1]);ys,ids=np.unique(q[order,1],return_index=True);xs=q[order[ids],0]
        lookup[name]=[name,n,region,np.column_stack((np.interp(yy,ys,xs),yy,old[:,2])).tolist(),rgb]
A["part_projection_corrections"]=[]
for name,n,region,pts,rgb in D["parts"]:
    if region=="depth":continue
    try:center,L,R,repaired=measured_lines(name,pts)
    except RuntimeError as e:
        A["part_results"][name]={"region":region,"view":n,"failed":True,"reason":str(e)}
        print("P488_PART_UNSUPPORTED",name,str(e),flush=True);save();continue
    v=views[n];width=(np.linalg.norm(center-L,axis=1)+np.linalg.norm(R-center,axis=1))*.5*scale
    confidence=float(edge_valid[name].mean())
    try:
        prior=None
        if region=="tendril":prior,_=tendril(name,np.column_stack((center,width/scale)),width)
        depth,thick,info=solve_depth(v,center,width,region,prior)
    except RuntimeError as e:
        A["part_results"][name]={"region":region,"view":n,"failed":True,"reason":str(e)};save();continue
    c=unproject(v,center,depth)
    l=unproject(v,L,edge_depth(v,L,depth,width));r=unproject(v,R,edge_depth(v,R,depth,width))
    mat=source_material(name,n,center,L,R)
    ob,verts,faces=rails_mesh("P488_"+name,c,l,r,thick,v,region,mat)
    iou=part_projection(v,verts,faces,L,R)
    # If the rasterized section differs, reconstruct directly from the
    # same rails with finer cross section not arbitrary width inflation.
    # The rail endpoints are exact; low projection fit flags the path.
    tracks[name]=(c.copy(),width.copy(),region,n,rgb)
    A["part_results"][name]={"region":region,"view":n,"measured_stations":130,"supported_fraction":confidence,"short_spans_interpolated":repaired,"primary_projected_part_iou":iou,"primary_center_reprojection_median_px":float(np.median(np.linalg.norm(project(v,c)-center,axis=1))),"left_width_px_min_max":[float(np.linalg.norm(center-L,axis=1).min()),float(np.linalg.norm(center-L,axis=1).max())],"right_width_px_min_max":[float(np.linalg.norm(R-center,axis=1).min()),float(np.linalg.norm(R-center,axis=1).max())],**info}
    if confidence<.80 or iou<.90 or A["corrected_sections"][name]["retained"]<124:A["part_results"][name]["needs_review"]=True
A["braid_side_connections"]=[{"path":n,"view":v,"direct_source_annotation":True,"cross_view_connection_verified":False} for n,v,rg,_,_ in E["added_parts"] if rg=="braid"]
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
        print("P488_RIBBON_TRIANGULATION",name,A["ribbon_triangulation"][name],flush=True);save()
        me=bpy.data.meshes.new("P488_ribbon_"+name);me.from_pydata([tuple(p) for p in vs],[],fs);me.update()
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
    v["manual_target"]=np.asarray(im)>0
    v["target"]=v["source_mask"].copy()
# Actual Blender mesh ray evaluation. Native-pixel primary masks are
# used; secondary 32x56 diagnostics explicitly not calibrated.
def hair_bvh(kind="hair"):
    hv=[];hf=[]
    for ob in hair:
        is_accessory=ob.name.startswith("P488_ribbon_")
        if (kind=="hair" and is_accessory) or (kind=="accessory" and not is_accessory):continue
        off=len(hv);hv.extend([ob.matrix_world@v.co for v in ob.data.vertices]);hf.extend([tuple(off+int(i) for i in f.vertices) for f in ob.data.polygons])
    return BVHTree.FromPolygons(hv,hf)
ht=hair_bvh()
def eval_view(n,v,target,dx=1,dy=1,show_head=True,suffix="",mesh_tree=None):
    active_tree=ht if mesh_tree is None else mesh_tree
    h,w=target.shape;pred=np.zeros_like(target);skin_visible=np.zeros_like(target)
    for j in range(h):
        for i in range(w):
            start=ray_origin(v,(i*dx,j*dy));dr=Vector(-v["d"])
            hit,_,_,dh=active_tree.ray_cast(start,dr,4*H)
            sh,_,_,ds=tree.ray_cast(start,dr,4*H)
            visible=hit is not None and (not show_head or sh is None or dh<ds)
            pred[j,i]=visible
            skin_visible[j,i]=show_head and sh is not None and (hit is None or dh>=ds)
    result={"iou":float((pred&target).sum()/max(1,(pred|target).sum())),"missing_px":int((target&~pred).sum()),"extra_px":int((pred&~target).sum()),"exposed_skin_px":int((target&skin_visible).sum()),"target_px":int(target.sum()),"camera_calibrated":False}
    pic=np.zeros((h,w,3),np.uint8)+35;pic[pred&target]=[160,160,160];pic[target&~pred]=[230,70,55];pic[pred&~target]=[60,145,230];pic[target&skin_visible]=[245,185,35]
    if suffix is not None:
        Image.fromarray(pic).save(O/(n+"_fit"+suffix+".png"))
        # Overlay the actual visible mesh projection on exact source RGB.
        overlay=source_panels[n].astype(float).copy()
        for bad,color in [(target&~pred,[255,50,50]),(pred&~target,[30,155,255]),(target&skin_visible,[255,190,30])]:
            overlay[bad]=.42*overlay[bad]+.58*np.array(color)
        edge=pred^ndi.binary_erosion(pred)
        overlay[edge]=[45,235,140]
        Image.fromarray(np.uint8(np.clip(overlay,0,255))).save(O/(n+"_source_overlay"+suffix+".png"))
    return result
primary=("front","back","posx","negx","top")
# Evaluate assembled primary geometry, including actual exposed scalp,
# before adding any correction. This is not just guide coverage.
def assess(suffix):
    return {n:eval_view(n,views[n],views[n]["target"],show_head=True,suffix=suffix) for n in primary}
def objective(stats):
    return float(np.mean([r["iou"]-.65*r["exposed_skin_px"]/max(1,r["target_px"]) for r in stats.values()]))
A["hair_only_projection"]={n:eval_view(n,v,v["target"],show_head=False,suffix="_hair_only") for n,v in views.items()}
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
# Fill only with interpolated long neighboring measured curves.
# No random short gap paths, no shell, no crossing arbitrary fragments.
# These are a lower hair layer under the main groom.
families={}
for name,(p,w,region,n,rgb) in tracks.items():
    if region in ("front","side","crown","rear_crown"):
        families.setdefault((n,region),[]).append((name,p,w,rgb))
for rnd in range(0):
    previous=len(hair)
    for (vn,region),items in families.items():
        # Order by native annotation start location in the corresponding view.
        items=sorted(items,key=lambda it:float(project(views[vn],it[1][0:1])[0,0] if vn in ("top","back","front") else project(views[vn],it[1][0:1])[0,1]))
        for left,right in zip(items,items[1:]):
            ln,p,w,rgb=left;rn,q,z,_=right
            # Do not interpolate across opposite sides of the central part.
            if vn in ("front","top") and (p[0,0]-GC[0])*(q[0,0]-GC[0])<0:continue
            N=90;t=np.linspace(0,1,N)
            def res(x):return np.column_stack([np.interp(t,np.linspace(0,1,len(x)),x[:,i]) for i in range(3)])
            p=res(p);q=res(q)
            if np.linalg.norm(p-q,axis=1).mean()>.13*H:continue
            if np.mean(np.sum(np.gradient(p,axis=0)*np.gradient(q,axis=0),axis=1))<=0:continue
            for frac in ((.5,) if rnd==0 else (.25,.75)):
                path=(1-frac)*p+frac*q
                out=[];valid=[]
                for x in path:
                    sh,no=proxy(x)
                    valid.append(skin_support(sh,no))
                    out.append(sh+no*.0045*H)
                # Long smooth supported segment only, never tiny debris.
                valid=np.asarray(valid,bool);labs,nlab=ndi.label(valid)
                if nlab==0:continue
                sz=np.bincount(labs)[1:];idx=np.where(labs==1+np.argmax(sz))[0]
                if len(idx)<35:continue
                path=np.asarray(out)[idx]
                if np.linalg.norm(np.diff(path,axis=0),axis=1).sum()<.065*H:continue
                path=ndi.gaussian_filter1d(path,3.,axis=0,mode="nearest")
                ww=np.full(len(path),.0105*H)
                sweep("P488_underlayer_%d_%03d"%(rnd,len(hair)-previous),path,ww,"gap_fill",material(rgb,"gap_fill"),views[vn])
    if len(hair)==previous:break
    ht=hair_bvh();after=assess(None)
    old_score=objective(current);new_score=objective(after)
    accept=new_score>old_score+.0003 and after["front"]["extra_px"]<=current["front"]["extra_px"]+max(6,int(.005*current["front"]["target_px"])) and sum(r["exposed_skin_px"] for r in after.values())<sum(r["exposed_skin_px"] for r in current.values())
    count=len(hair)-previous
    A["assembly_iterations"].append({"round":rnd+1,"new_locks":count,"accepted":bool(accept),"score_before":old_score,"score_candidate":new_score,"candidate_stats":after})
    if accept:current=after
    else:
        for ob in hair[previous:]:bpy.data.objects.remove(ob,do_unlink=True)
        del hair[previous:];regions["gap_fill"]-=count
        ht=hair_bvh()
    print("P488_ASSEMBLY_ROUND",rnd+1,"added",count,"accepted",accept,flush=True);save()
A["assembly_after"]=current
A["remaining_exposed_skin_px"]={n:r["exposed_skin_px"] for n,r in current.items()}
A["assembly_objective_before"]=objective(A["assembly_before"])
A["assembly_objective_after"]=objective(current)
for n,v in views.items():
    A["quality_views"][n]=eval_view(n,v,v["target"],show_head=n not in ("top","bottom"))
    print("P488_FIT",n,A["quality_views"][n],flush=True);save()
A["accessory_projection"]={}
if any(ob.name.startswith("P488_ribbon_") for ob in hair):
    at=hair_bvh("accessory")
    for n,v in views.items():
        if accessory_masks[n].any():
            A["accessory_projection"][n]=eval_view(n,v,accessory_masks[n],show_head=False,suffix="_accessory",mesh_tree=at)
save()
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
A.update({"geometry_generated":True,"hair_components":len(hair),"regions":regions,"whole_head_shell_exported":False,"quality_pass":False,"source_rgb_sampled":True,"source_texture_used":True})
save()
bpy.ops.export_scene.gltf(filepath=str(O/"P488_assembled_review.glb"),export_format="GLB",use_selection=True,export_animations=False,export_draco_mesh_compression_enable=False)
A["limitations"].append("P488 preserves source negative space and separates approximate hair/accessory masks. Rail trimming can omit uncertain sections; no unobserved gap fill. Hair-only and assembled projection metrics are separate. Silver/gray color segmentation, semantic locks, camera calibration and depth remain unverified; diagonal masks remain diagnostic.")
A["geometry_review_pass"]=bool(all(r["iou"]>=.90 and r["exposed_skin_px"]/max(1,r["target_px"])<=.01 for r in A["assembly_after"].values()) and all(not r.get("needs_review",False) for r in A["part_results"].values()))
A["completed"]=True;A["failed_parts"]=[n for n,p in A["part_results"].items() if p.get("failed")];save();print("P488_REVIEW_COMPLETE",len(hair),"failed_parts",A["failed_parts"],flush=True)
if A["failed_parts"] or not A["geometry_review_pass"]:raise RuntimeError("Review GLB exported; part support or assembly coverage gate failed.")
