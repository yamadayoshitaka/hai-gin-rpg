"""Blender native single-view inference review. No pre-existing model is loaded.
The rear/side skull are inferred and never qualify as independent observations.
"""
import bpy,bmesh,sys,math,json,hashlib,time,os
from pathlib import Path
from mathutils import Vector
from PIL import Image,ImageDraw
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from p232_anatomy import material,build_eye,mesh
src,inp,out,cid=sys.argv[sys.argv.index("--")+1:]
src,inp,out=map(Path,(src,inp,out));out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
q=json.loads((inp/"intake.json").read_text())
assert q["source_sha256"]==sha(src) and q["input_image_count"]==1 and q["landmark_count"]==478
a={"character":cid,"source_sha256":sha(src),"input_image_count":1,"api_calls":0,"existing_model_reused":False,"full_pipeline_pass":False,"releaseApproved":False,"camera_calibrated":False,"four_view_quality":"NOT_MEASURABLE_FROM_ONE_VIEW","status":"STARTED","parts":{}}
def save():(out/"audit.json").write_text(json.dumps(a,indent=2))
save()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
p=np.asarray(q["landmarks"],float);w,h=q["source_dimensions"];oval=q["oval"]
ox,oy=np.mean(p[oval,:2],axis=0);scale=.15/max(np.ptp(p[oval,0]),1)
# MediaPipe depth is an estimate in image-coordinate units, not a 3D measurement.
# Canonical head axes estimated from paired eye/face landmarks. The image
# is three-quarter view; do not bake its tilt into frontal anatomy.
origin=np.array([ox,np.median(p[oval,2]),-oy])
def raw3(v):return np.array([v[0],v[2],-v[1]])
xaxis=raw3(p[473])-raw3(p[468]);xaxis/=np.linalg.norm(xaxis)
up=raw3(p[10])-raw3(p[152]);up-=xaxis*np.dot(up,xaxis);up/=np.linalg.norm(up)
yaxis=np.cross(up,xaxis);yaxis/=np.linalg.norm(yaxis)
R=np.stack([xaxis,yaxis,up])
def world(v):return tuple(R@(raw3(v)-origin)*scale)
def source_uv(v):
    q=R.T@np.asarray(v)/scale+origin
    return (float(q[0]/w),float(1+q[2]/h))
use_front_texture=False
front_pixels=None
front_path=None
a["orientation_inference"]={"basis":R.tolist(),"source_pose_corrected":True,"certified":False}
# Fixed anatomical connectivity avoids Delaunay folds across cheek and lip.
# Generic canonical geometry is only a prior; original image landmarks
# control person-specific proportions. Hidden anatomy is still inferred.
canonical=json.loads((Path(__file__).resolve().parent/"mediapipe_canonical_reference.json").read_text())
assert len(canonical["vertices"])==468
fs=[tuple(t) for t in canonical["triangles"]]
observed=np.asarray([world(v) for v in p[:468]],float)
# P305: actual AI candidate geometry input. Preserve original image identity
# mapping and hair paths, but fit x/z from frontal reference and y from
# profile reference. Generated views are not independently measured cameras.
ref_manifest=os.environ.get("FACE_REFERENCE_MANIFEST")
if ref_manifest:
    rp=Path(ref_manifest);rm=json.loads(rp.read_text())
    preview=os.environ.get("FACE_PARTIAL_RENDER_REVIEW")=="1"
    assert rm["source_sha256"]==sha(src) and (preview or not rm["missing_geometry_references"])
    images={}
    for name,entry in rm["cells"].items():
        if entry.get("safety_pass") is not True and preview:continue
        if preview and name=="mouth_open":continue # rejected for identity by visual review
        if not entry.get("format_pose_candidate_pass") and not (preview and name in ("hair_side","closed_eyes")):continue
        path=rp.parent/entry["path"]
        assert sha(path)==entry["sha256"]
        im=bpy.data.images.load(str(path.resolve()));im.name="AI_candidate_"+name;im.pack()
        images[name]=entry["sha256"]
    def load_points(name):
        e=rm["cells"][name];d=json.loads((rp.parent/e["landmarks_path"]).read_text())
        assert d["source_sha256"]==e["sha256"]
        p2=np.asarray(d["landmarks"],float)
        assert p2.shape==(478,3) and np.isfinite(p2).all()
        return p2
    fp=load_points("bald_front")
    # P313: align texture to the same landmark correspondence as geometry.
    # Original three-quarter pixels remain available for the independent hair profile.
    use_front_texture=os.environ.get("FACE_FRONT_TEXTURE_REFIT")=="1"
    if use_front_texture:
        front_pixels=fp.copy()
        front_path=rp.parent/rm["cells"]["bald_front"]["path"]
        a["front_texture_refit"]={"source_sha256":sha(front_path),"method":"frontal hair-free UV with semantic landmark correspondence","original_source_retained":True}

    sp=load_points("bald_side") if "bald_side" not in rm["missing_geometry_references"] else None
    height=max(np.linalg.norm(observed[10]-observed[152]),.08)
    axis=fp[263,:2]-fp[33,:2];axis/=np.linalg.norm(axis)
    upright=np.array([axis[1],-axis[0]])
    fc=fp[oval,:2].mean(0);fd=fp[:468,:2]-fc
    fac=height/max(np.linalg.norm(fp[10,:2]-fp[152,:2]),1)
    xy=np.column_stack((fd@axis,fd@upright))*fac
    xy+=np.median(observed[:,[0,2]],axis=0)-np.median(xy,axis=0)
    # Profile horizontal position gives an inferred sagittal depth. Use
    # common landmark identities and clamp outliers to source-compatible
    # scale. Nose must point toward negative local Y.
    original_observed=observed.copy()
    front_weight=.82 if use_front_texture else (.45 if preview else .65)
    observed[:,[0,2]]=(1-front_weight)*observed[:,[0,2]]+front_weight*xy
    depth_weight=0.
    if sp is not None:
        scenter=np.median(sp[:468,0]);saxis=sp[:468,0]-scenter
        sign=-1 if saxis[1]>0 else 1
        sfac=height/max(np.linalg.norm(sp[10,:2]-sp[152,:2]),1)
        depth=sign*saxis*sfac+np.median(observed[:,1])
        depth=np.clip(depth,np.median(observed[:,1])-.065,np.median(observed[:,1])+.065)
        depth_weight=.55
        observed[:,1]=.45*observed[:,1]+.55*depth
    a["ai_reference_geometry"]={"packed_images":images,"frontal_xz_weight":front_weight,"profile_depth_weight":depth_weight,"landmark_rms_change_m":float(np.sqrt(np.mean((observed-original_observed)**2))),"back_reference":"inferred skull; not measured","calibration_verified":False,"identity_verified":False,"preview_only":preview,"missing_geometry_references":rm["missing_geometry_references"],"hair_side_and_closed_eyes":"visual reference only; no certified geometric fitting","mouth_open":"excluded from preview identity fitting" if preview else "candidate"}
    a["four_view_quality"]="AI_CANDIDATES_NOT_CERTIFIED"
else:
    a["ai_reference_geometry"]={"status":"NO_AI_IMAGE_GENERATION" if os.environ.get("FACE_SKULL_FIRST")=="1" else "LEGACY_SINGLE_VIEW_REVIEW_ONLY"}

c=np.asarray(canonical["vertices"],float)[:,[0,2,1]]
c[:,1]*=-1
# Align generic anatomy in each axis with robust observed quantiles.
for ax in (0,1,2):
    lo,hi=np.quantile(c[:,ax],[.05,.95]);ol,oh=np.quantile(observed[:,ax],[.05,.95])
    fac=(oh-ol)/max(hi-lo,1e-8)
    if ax==1:fac=np.clip(fac,.008,.014)
    c[:,ax]=(c[:,ax]-np.median(c[:,ax]))*fac+np.median(observed[:,ax])
adj=[set() for _ in range(468)]
for t in fs:
    for j in t:adj[j].update(k for k in t if k!=j)
delta=observed-c
# Smooth per-vertex displacement, not the anatomical depth prior.
for _ in range(5):
    nxt=delta.copy()
    for j,ne in enumerate(adj):
        if ne:nxt[j]=.82*delta[j]+.18*np.mean(delta[list(ne)],axis=0)
    delta=nxt
delta[:,1]=np.clip(delta[:,1],-.012,.012)
tri=np.asarray(fs,int)
def diagnostics(v):
    a1=v[tri[:,1]]-v[tri[:,0]];a2=v[tri[:,2]]-v[tri[:,0]]
    cross=np.cross(a1,a2)
    area=np.linalg.norm(cross,axis=1)
    ref=np.cross(c[tri[:,1]]-c[tri[:,0]],c[tri[:,2]]-c[tri[:,0]])
    flip=(np.sum(cross*ref,axis=1)<0)
    edges=np.stack([np.linalg.norm(a1,axis=1),np.linalg.norm(a2,axis=1),np.linalg.norm(a2-a1,axis=1)],axis=1)
    ratio=edges.max(1)/np.maximum(edges.min(1),1e-8)
    err=np.linalg.norm(v[:,[0,2]]-observed[:,[0,2]],axis=1)
    return {"flipped_against_anatomical_prior":int(flip.sum()),"near_degenerate_faces":int((area<1e-9).sum()),"edge_ratio_p95":float(np.quantile(ratio,.95)),"source_xz_rms_m":float(np.sqrt(np.mean(err**2)))}
trials=[]
# Alternate depth/shape regularization strengths; never claim P245 from proxy scores.
for xy,dy in ((.82,.28),(.68,.22),(.55,.15),(.40,.10)):
    v=c+delta*np.array([xy,dy,xy])
    d=diagnostics(v);trials.append((d,v,xy,dy))
d,coords,xy,dy=min(trials,key=lambda t:(t[0]["flipped_against_anatomical_prior"],t[0]["near_degenerate_faces"],t[0]["source_xz_rms_m"]))
a["anatomical_reconstruction"]={"method":"source fitted generic anatomical topology with regularized depth","canonical_reference_sha":canonical["git_blob_sha"],"trial_scores":[dict(xy=x,depth=y,**m) for m,_,x,y in trials],"selected":dict(xy=xy,depth=dy,**d),"source_certified":False}
# Later iris/lid and action landmarks follow the actual fitted geometry,
# while UVs retain the original image pixel coordinates.
landmark_world=np.vstack([coords,observed[:0]])
old_world=world
for j in (468,469,470,471,472,473,474,475,476,477):
    corner=33 if j<473 else 263
    anchor=468 if j<473 else 473
    shift=coords[corner]-observed[corner]
    landmark_world=np.vstack([landmark_world,np.asarray(old_world(p[j]))+shift])
def world(v):
    # Exact landmark calls must be aligned with the fitted surface. Other
    # arbitrary source pixel paths (hair) retain the camera-space transform.
    dist=np.linalg.norm(p-np.asarray(v),axis=1);i=int(np.argmin(dist))
    return tuple(landmark_world[i]) if dist[i]<1e-7 else old_world(v)
# P315: instantiate a person-scaled cranial vault prior before constructing
# the facial surface. Its posterior surface is sampled directly at the seam.
skull_first=os.environ.get("FACE_SKULL_FIRST")=="1"
material_refit=os.environ.get("FACE_MATERIAL_SEPARATION")=="1"
if skull_first:
    from p315_skull_prior import load_templates,skull,close_on_vault
    assert not ref_manifest,"P315 is intentionally single source, no generated references"
    template_root=Path(__file__).resolve().parent/"templates"/"commander-female"
    prior=load_templates(template_root)
    skull_center,skull_radii=skull(coords,prior)
    a["p315_skull_prior"]={**prior,"center_m":skull_center.tolist(),"radii_m":skull_radii.tolist(),"inferred_not_observed":True}
    save()
vs=coords.tolist()
me=bpy.data.meshes.new("New single-image facial surface");me.from_pydata(vs,[],fs);me.update()
ob=bpy.data.objects.new(cid+"_new_head_INCOMPLETE",me);sc.collection.objects.link(ob)
ob["p313_refit"]=bool(use_front_texture or skull_first)
bm=bmesh.new();bm.from_mesh(me)
# Preserve the original landmark index before topology edits. Reprojecting
# a smoothed vertex into the source image changes its semantic pixel.
original_id=bm.verts.layers.int.new("source_landmark_id")
for v in bm.verts:v[original_id]=v.index
# Discard isolated vertices; determine actual perimeter of triangulation.
for v in list(bm.verts):
    if not v.link_edges:bm.verts.remove(v)
boundary=[e for e in bm.edges if e.is_boundary];adj={}
for e in boundary:
    u,v=e.verts;adj.setdefault(u,[]).append(v);adj.setdefault(v,[]).append(u)
assert adj and all(len(x)==2 for x in adj.values()),"invalid facial boundary"
start=next(iter(adj));loop=[start];prev=None;cur=start
while True:
    nxt=next(v for v in adj[cur] if v!=prev)
    if nxt==start:break
    assert nxt not in loop
    loop.append(nxt);prev,cur=cur,nxt
assert len(loop)==len(adj),"multiple boundary loops"
# Assign source UVs to all existing facial faces; rear uses inferred plain skin.
uv=bm.loops.layers.uv.new("SourceUV")
for f in bm.faces:
    f.material_index=0
    for l in f.loops:
        idx=l.vert[original_id]
        l[uv].uv=(float(front_pixels[idx,0]/512),float(1-front_pixels[idx,1]/512)) if use_front_texture else (float(p[idx,0]/w),float(1-p[idx,1]/h))
front_faces=len(bm.faces)
a["source_uv_mapping"]="hair-free frontal landmark pixels locked to anatomy" if use_front_texture else "original landmark pixels locked to anatomical indices"
if skull_first:
    close_on_vault(bm,loop,skull_center,skull_radii)
    a["anatomical_reconstruction"]["method"]="P315 measured proportion cranial vault with continuous facial seam"
else:
    # Generic inferred rear volume; no Iris control cage or person-specific geometry.
    old=loop;center=Vector((0,.075,0.035))
    if use_front_texture:
        # Forehead landmark 10 is well below the top of the visible scalp.
        # Fit the missing cranial vault height from the bald front image.
        face_h=max(float(np.linalg.norm(coords[10]-coords[152])),.08)
        crown_extra=face_h*max(.18,min(.50,(front_pixels[10,1]-17)/max(front_pixels[152,1]-front_pixels[10,1],1)))
        center=Vector((0,.083,float(coords[10,2])*.48))
        a["cranial_vault_extension_m"]=float(crown_extra)
    # Regularize the silhouette boundary depth before extending the hidden skull.
    edge_depth=np.array([v.co.y for v in loop]);smooth_depth=edge_depth.copy()
    for _ in range(18):smooth_depth=.5*smooth_depth+.25*(np.roll(smooth_depth,1)+np.roll(smooth_depth,-1))
    for k in range(1,21):
        t=k/21;rr=math.cos(t*math.pi/2)
        ring=[]
        for idx,v in enumerate(loop):
            x,y,z=v.co
            yy=(1-t)*((1-t)*y+t*smooth_depth[idx])+center.y*math.sin(t*math.pi/2)
            zz=z*rr+center.z*(1-rr)
            if use_front_texture:
                upper=max(0.,min(1.,(z-float(coords[168,2]))/max(float(coords[10,2]-coords[168,2]),.01)))
                zz+=crown_extra*math.sin(math.pi*t)**.85*upper**1.2
            ring.append(bm.verts.new((x*rr,yy,zz)))
        for i in range(len(old)):
            f=bm.faces.new((old[i],old[(i+1)%len(old)],ring[(i+1)%len(old)],ring[i]));f.material_index=1
        old=ring
    cap=bm.verts.new(center)
    for i in range(len(old)):
        f=bm.faces.new((old[i],old[(i+1)%len(old)],cap));f.material_index=1
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bad=sum(not e.is_manifold for e in bm.edges)
bm.to_mesh(me);bm.free();me.update()
for f in me.polygons:f.use_smooth=True
orig=bpy.data.images.load(str(inp/"original.png"));orig.pack()
from mathutils import Color
source_rgb=np.asarray(Image.open(front_path if use_front_texture else inp/"original.png").convert("RGB"))/255.
# Sample the central cheek and forehead, excluding black/white outliers.
pts=[(front_pixels if use_front_texture else p)[i,:2].astype(int) for i in (50,101,118,119,330,347,348,9,151)]
samples=np.concatenate([source_rgb[max(0,y-2):y+3,max(0,x-2):x+3].reshape(-1,3) for x,y in pts])
valid=samples[(samples[:,0]>samples[:,2]*1.03)&(samples.mean(1)>.30)&(samples.mean(1)<.93)]
c=np.median(valid if len(valid) else samples,axis=0)
linear=tuple(float(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)
skin=material("Inferred hidden skin",linear,.8)
a["skin_swatch_srgb"]=c.tolist()
front=material("Observed source pixels",(.62,.44,.37),.75)
def texmat(mat,img,uvname):
    nt=mat.node_tree;n=nt.nodes.new("ShaderNodeTexImage");n.image=img
    uvn=nt.nodes.new("ShaderNodeUVMap");uvn.uv_map=uvname
    nt.links.new(uvn.outputs["UV"],n.inputs["Vector"]);nt.links.new(n.outputs["Color"],nt.nodes["Principled BSDF"].inputs["Base Color"])
face_image=orig
if use_front_texture:
    face_image=bpy.data.images.load(str(front_path.resolve()));face_image.pack()
    a["hair_free_face_texture"]=True
lid_image=face_image
if material_refit:
    from p316_source_materials import materials
    profile=Path(__file__).resolve().parents[2]/"assets"/"face-jobs"/cid/"hair_profile.json"
    mpath,lpath,ma=materials(Image.open(inp/"original.png"),p,oval,out,profile)
    face_image=bpy.data.images.load(str(mpath));face_image.pack()
    lid_image=bpy.data.images.load(str(lpath));lid_image.pack()
    a["material_separation"]=ma
    # Hidden surfaces share the same base pigmentation instead of forming
    # a hard contrast against the projected facial material.
    c=np.asarray(ma["skin_base_srgb"])
    linear=tuple(float(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c)
    skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(*linear,1)
texmat(front,face_image,"SourceUV")
me.materials.append(front);me.materials.append(skin)
# Source UV exists even on the inferred region but the latter deliberately
# does not pretend to have a rear-view original texture.
a.update(head_vertices=len(me.vertices),head_faces=len(me.polygons),observed_texture_faces=front_faces,nonmanifold_edges=bad,front_texture=True,back_texture="estimated material only",status="NEW_HEAD_CREATED")
save()
# Render the new head before separate anatomical prototypes.
sc.render.engine="CYCLES";sc.cycles.samples=48 if os.environ.get("FACE_PARTIAL_RENDER_REVIEW")=="1" else 64
# Distribution Blender may be built without OpenImageDenoiser. Default to portable CPU rendering.
sc.cycles.use_denoising=os.environ.get("FACE_ENABLE_OIDN","0")=="1"
a["render_backend"]={"engine":"CYCLES","denoising_requested":bool(sc.cycles.use_denoising),"denoising_active":bool(sc.cycles.use_denoising),"samples":sc.cycles.samples,"fallbacks":[]};save()
sc.render.resolution_x=512;sc.render.resolution_y=512;sc.render.resolution_percentage=100
sc.render.image_settings.file_format="JPEG";sc.view_settings.view_transform="AgX";sc.view_settings.exposure=-.45
sc.world=bpy.data.worlds.new("Review world");sc.world.use_nodes=True
sc.world.node_tree.nodes["Background"].inputs[0].default_value=(.3,.3,.3,1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value=.32
cd=bpy.data.cameras.new("Review camera");cd.type="ORTHO";cd.ortho_scale=.27
cam=bpy.data.objects.new("Review camera",cd);sc.collection.objects.link(cam);sc.camera=cam
for name,pos,power in [("Key",(-.3,-.45,.35),3),("Fill",(.3,-.3,.15),1.5),("Rim",(0,.3,.3),2)]:
    ld=bpy.data.lights.new(name,"AREA");ld.energy=power;ld.size=.4
    lo=bpy.data.objects.new(name,ld);sc.collection.objects.link(lo);lo.location=pos;lo.rotation_euler=(-lo.location).to_track_quat("-Z","Y").to_euler()
def render(name,angle,target=Vector((0,0,0)),size=.27):
    cd.ortho_scale=size
    if angle=="source":
        direction=Vector(R@np.array([0.,-1.,0.])).normalized()
        cam.location=target+direction*.6
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    else:
        t=math.radians(angle);cam.location=target+Vector((math.sin(t)*.6,-math.cos(t)*.6,0))
        cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    path=out/(name+".jpg");sc.render.filepath=str(path)
    try:
        bpy.ops.render.render(write_still=True)
    except RuntimeError as exc:
        msg=str(exc).lower()
        if not sc.cycles.use_denoising or not any(k in msg for k in ("denois","openimagedenoiser","oidn")):raise
        sc.cycles.use_denoising=False
        sc.cycles.samples=max(48,sc.cycles.samples)
        a["render_backend"]["denoising_active"]=False
        a["render_backend"]["samples"]=sc.cycles.samples
        a["render_backend"]["fallbacks"].append({"frame":name,"error":str(exc),"action":"retry same frame without denoiser"});save()
        bpy.ops.render.render(write_still=True)
    if not path.is_file() or path.stat().st_size<1000:raise RuntimeError("render output missing: "+name)
    return path
bpy.context.preferences.filepaths.save_version=0
blend=out/(cid+"_head_INCOMPLETE.blend");bpy.ops.wm.save_as_mainfile(filepath=str(blend))
a["head_blend_sha256"]=sha(blend);save()
sheet=Image.new("RGB",(2048,1024),(35,35,35))
draw=ImageDraw.Draw(sheet)
with Image.open(inp/"original.png") as im:
    im.thumbnail((512,512));sheet.paste(im,((512-im.width)//2,(512-im.height)//2))
with Image.open(inp/"source_landmarks.jpg") as im:
    im.thumbnail((512,512));sheet.paste(im,(512+(512-im.width)//2,(512-im.height)//2))
for i,ang in enumerate((0,90,180,270)):
    path=render("head_"+str(ang),ang)
    with Image.open(path) as im:sheet.paste(im,(i*512,512))
    draw.text((i*512+12,524),f"BLENDER {ang} deg / inferred",fill="white")
    sheet.save(out/"single_source_review.jpg",quality=94)
    a["head_render_count"]=i+1;save()
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
g=out/(cid+"_head_INCOMPLETE.glb");bpy.ops.export_scene.gltf(filepath=str(g),export_format="GLB",use_selection=True)
a["head_glb_sha256"]=sha(g);save()
# Separate eye prototypes, with per-part UV projection on the iris and lids.
ob.hide_render=True;ob.hide_set(True)
white=material("Estimated sclera",(.75,.72,.68),.35)
pupil=material("Pupil",(.01,.01,.01),.3)
skinpart=material("Source eyelid pixels",(.62,.44,.37),.7);texmat(skinpart,lid_image,"LidSourceUV")
if use_front_texture:
    # Map arbitrary eyelid vertices using nearest fitted facial landmarks.
    def source_uv(v):
        v=np.asarray(v,float);dist=np.linalg.norm(coords[:,[0,2]]-v[[0,2]],axis=1)
        ids=np.argsort(dist)[:4];weights=1/np.maximum(dist[ids],.0003)**2;uv=np.average(front_pixels[ids,:2],axis=0,weights=weights)
        return (float(uv[0]/512),float(1-uv[1]/512))
source=Image.open(inp/"original.png").convert("RGB")
created=[]
for label,centerid,corners,irisids in [("R",468,(33,133),[469,470,471,472]),("L",473,(362,263),[474,475,476,477])]:
    before=set(sc.objects)
    try:
        cx,cy,cz=world(p[centerid]);left,right=[Vector(world(p[k])) for k in corners]
        cx=(left.x+right.x)*.5;half=max(abs(right.x-left.x)*.5,.005)
        # Actual relaxed front surface samples, not uncorrected iris depth.
        near=coords[(np.abs(coords[:,0]-cx)<half*1.2)&(np.abs(coords[:,2]-cz)<half*.7)]
        if len(near):cy=float(np.quantile(near[:,1],.22))
        rad=max(half*1.12,.005);ir=max(.001,min(rad*.48,float(np.mean(np.linalg.norm(p[irisids,:2]-p[centerid,:2],axis=1)))*scale))
        eye_pixels=front_pixels if use_front_texture else p
        ew,eh=(512,512) if use_front_texture else (w,h)
        cp=eye_pixels[centerid,:2];rpx=max(2,float(np.max(np.linalg.norm(eye_pixels[irisids,:2]-cp,axis=1))))
        box=(max(0,int(cp[0]-rpx)),max(0,int(cp[1]-rpx)),min(ew,int(math.ceil(cp[0]+rpx))),min(eh,int(math.ceil(cp[1]+rpx))))
        crop=(Image.open(front_path).convert("RGB") if use_front_texture else source).crop(box);path=out/("iris_"+label+"_source.png");crop.save(path)
        iris_audit={}
        if material_refit:
            from p316_source_materials import iris
            pigment,iris_audit=iris(source,p,centerid,irisids,out,label)
            img=bpy.data.images.load(str(pigment));img.pack()
        else:
            img=bpy.data.images.load(str(path));img.pack()
        imat=material("Original iris crop "+label,(.2,.3,.4),.35);texmat(imat,img,"IrisUV")
        upper_ids,lower_ids=((159,160,158),(145,144,153)) if label=="R" else ((386,385,387),(374,373,380))
        upper_z=float(np.median([world(p[i])[2] for i in upper_ids]));lower_z=float(np.median([world(p[i])[2] for i in lower_ids]))
        upper_angle=float(np.clip(math.asin(float(np.clip((upper_z-cz)/rad,0,.5))),.12,.31))
        lower_angle=-float(np.clip(math.asin(float(np.clip((cz-lower_z)/rad,0,.5))),.08,.19))
        # Keep the lid closure invariant; use the measured opening if it passes.
        try:
            globe,lids,qa=build_eye(label,(cx,cy+rad-.0025,cz),rad,half,upper_angle,lower_angle,skinpart,white,imat,pupil,ir)
        except ValueError:
            for obj in list(set(sc.objects)-before):bpy.data.objects.remove(obj,do_unlink=True)
            globe,lids,qa=build_eye(label,(cx,cy+rad-.0025,cz),rad,half,.26,-.13,skinpart,white,imat,pupil,ir)
        qa["measured_upper_angle"]=upper_angle;qa["measured_lower_angle"]=lower_angle
        for ch in globe.children:
            if ch.name.startswith("iris_"):
                uv=ch.data.uv_layers.new(name="IrisUV")
                for l in ch.data.loops:
                    v=ch.data.vertices[l.vertex_index].co
                    uv.data[l.index].uv=(.5+.5*v.x/ir,.5+.5*v.z/ir)
        for lid in lids:
            uv=lid.data.uv_layers.new(name="LidSourceUV")
            for l in lid.data.loops:
                v=lid.data.vertices[l.vertex_index].co
                uv.data[l.index].uv=source_uv(v)
        # Separate lash ribbon on the upper lid rim, including identical blink deformation.
        upper=next(l for l in lids if l.name.startswith("upper_lid"))
        lashmat=material("Source dark lash "+label,(.052,.032,.025),.53)
        basekey=upper.data.shape_keys.key_blocks["Basis"];blinkkey=upper.data.shape_keys.key_blocks[1]
        nu,nv=81,15;stride=nu*nv
        def lash_positions(key):
            vs=[]
            for i in range(1,nu-1):
                t=2*i/(nu-1)-1;rim=key.data[stride+i*nv].co.copy();adj=key.data[stride+i*nv+1].co.copy()
                toward=(adj-rim).normalized();width=.00045+.0011*max(0.,1-t*t)**.55
                rim.y-=.00032;tip=rim+toward*width;tip.y-=.00016
                vs.extend([tuple(rim),tuple(tip)])
            return vs
        lv=lash_positions(basekey);lf=[(i*2,i*2+1,i*2+3,i*2+2) for i in range(nu-3)]
        lashes=mesh("upper_lid_"+label+"_lashes",lv,lf,lashmat)
        lashes.shape_key_add(name="Basis");lk=lashes.shape_key_add(name="blink_"+label)
        for vv,co in zip(lk.data,lash_positions(blinkkey)):vv.co=co
        created.extend(set(sc.objects)-before)
        a["parts"][label]={"status":"SEPARATE_PROTOTYPE","iris_source_size":list(crop.size),"iris_source_sha256":sha(path),"lid_source_uv":True,"pigment":iris_audit,**qa}
    except Exception as exc:
        for x in list(set(sc.objects)-before):bpy.data.objects.remove(x,do_unlink=True)
        a["parts"][label]={"status":"FAILED","error":str(exc)}
    save()
if created:
    target=Vector((0,0,0))
    globes=[x for x in created if x.name.startswith("sclera_")]
    if globes:target=sum((x.location for x in globes),Vector())/len(globes)
    path=render("independent_eye_parts",0,target,.13)
    with Image.open(path) as im:sheet.paste(im,(1024,0))
    draw.text((1036,12),"Independent eye prototype",fill="white")
    sheet.save(out/"single_source_review.jpg",quality=94)
    bpy.ops.object.select_all(action="DESELECT")
    for x in created:x.select_set(True)
    pg=out/(cid+"_eye_parts_INCOMPLETE.glb");bpy.ops.export_scene.gltf(filepath=str(pg),export_format="GLB",use_selection=True)
    a["parts_glb_sha256"]=sha(pg)
    bp=out/(cid+"_head_and_separate_parts_INCOMPLETE.blend");bpy.ops.wm.save_as_mainfile(filepath=str(bp));a["parts_blend_sha256"]=sha(bp)
    save()
from blender_motion_integration import integrate
integrate(sc,ob,created,p,world,source,scale,orig,texmat,render,out,cid,a,save,source_uv)
# Verify actual head GLB in a clean scene.
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(g))
m=[x for x in bpy.context.scene.objects if x.type=="MESH"];assert m and any(x.data.uv_layers for x in m)
a["head_glb_reimported"]=True
a["status"]="P318_SOURCE_DETAIL_REVIEW" if material_refit else ("P315_SKULL_PRIOR_MOTION_REVIEW" if skull_first else "PARTIAL_MOTION_INTEGRATION_REVIEW")
a["remaining"]=["independent multi-view references and calibration","source-certified four direction scores","true scalp shape and independent hair with motion","ear nose lip anatomy and socket seams","dental collision, part texture and voice sync","source-validated expressions and visemes","final quality and deployment"]
save();print("SINGLE SOURCE BLENDER AUDIT",json.dumps(a),flush=True)
