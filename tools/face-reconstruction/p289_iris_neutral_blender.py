"""P289 Iris-specific neutral reconstruction inside real Blender.
Cross-section/profile constraints (not voxel hull). First review only.
No old model or synthetic generic head is imported. Facial openings, anatomical
ears, independent hair, action rig and final content gate are subsequent stages.
"""
import bpy, bmesh, math, sys, hashlib, json
from pathlib import Path
from mathutils import Vector
import numpy as np
from PIL import Image
args=sys.argv[sys.argv.index("--")+1:]
src,out=map(Path,args);out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((src/"intake.json").read_text())
assert manifest["character"]=="iris" and len(manifest["cells"])==40
names="front front45 side90 back side270 front315".split()
images={}
for name in names:
    p=src/"01_bald"/(name+".png")
    assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest["cells"]["01_bald/"+name+".png"]["png_sha256"]
    with Image.open(p) as im: images[name]=np.asarray(im.convert("RGB").resize((512,512)),dtype=np.float64)
def silhouette(a):
    r,g,b=a.transpose(2,0,1)
    mask=(r-b>13)&(r>88)&(g>60)&(r-g>3)
    lo=[];hi=[]
    for row in mask:
        q=np.flatnonzero(row)
        lo.append(q[0] if len(q)>3 else np.nan)
        hi.append(q[-1] if len(q)>3 else np.nan)
    def fill(v):
        v=np.array(v);good=np.isfinite(v)
        return np.interp(np.arange(512),np.flatnonzero(good),v[good])
    return fill(lo),fill(hi)
edges={n:silhouette(a) for n,a in images.items()}
# All source images share approximate crown/eye heights. Scale is a nominal
# estimate only; eye/ear/side observations are not real photographic calibration.
# Width excludes the protruding external ears, which must be modeled separately.
frontlo,fronthi=edges["front"]
left,right=edges["side90"];otherleft,otherright=edges["side270"]
rows=np.arange(512.)
width=(fronthi-frontlo)/2
earrows=np.arange(164,254)
width[earrows]=np.interp(earrows,[164,180,200,220,240,253],[111,110,107,104,99,103])
# Use opposite profiles together, align their image center by mirror convention.
near=.5*(left-295+217-otherright)
far=.5*(right-295+217-otherleft)
# Reduce small segmentation jitter without replacing measured major contours.
def sm(v,r=2):
    q=np.pad(v,(r,r),mode="edge")
    return np.convolve(q,np.ones(2*r+1)/(2*r+1),mode="valid")
width=sm(width);near=sm(near);far=sm(far)
# Local front relief widths follow the Iris nose, lip and chin observations.
# In contrast to an elliptical hull, nasal protrusion is narrow, and mouth
# and chin use broad relief. Eye recess estimates are restricted to the face.
scale=.00065
top=10.;bottom=405.;h=225;w=256
def curve(y,t):
    rad=np.interp(y,rows,width)
    f=np.interp(y,rows,near)
    b=np.interp(y,rows,far)
    mid=(f+b)/2
    dep=(b-f)/2
    x=rad*np.sin(t)
    c=np.cos(t)
    nose=np.interp(y,[top,176,193,216,236,248,257,270,bottom],[0,0,5,19,39,26,3,0,0])
    lip=np.interp(y,[top,255,272,287,296,310,bottom],[0,0,8,4,6,0,0])
    # Remove broad spreading of the profile protrusion, retaining it at x=0.
    relief=(nose*(1-np.exp(-(x/23.)**2))+lip*(1-np.exp(-(x/48.)**4)))*np.maximum(c,0)**3
    # Bilateral orbital recession derived from the observed eye centers.
    eye=np.exp(-((y-186.)/17.)**2)*np.exp(-((np.abs(x)-53.)/23.)**2)*7.*np.maximum(c,0)**3
    d=mid-dep*c+relief+eye
    return np.stack((x*scale,d*scale,(bottom-y)*scale),axis=-1)
ys=np.linspace(top,bottom,h+1)
ts=np.linspace(0,2*np.pi,w,endpoint=False)
grid=curve(*np.meshgrid(ys,ts,indexing="ij"))
# Start at a small closed crown; close the neck base separately.
grid[0,:,:2]=np.mean(grid[0,:,:2],axis=0)+.08*(grid[0,:,:2]-np.mean(grid[0,:,:2],axis=0))
verts=grid.reshape(-1,3).tolist()
faces=[]
for i in range(h):
    for j in range(w):
        a=i*w+j;b=i*w+(j+1)%w
        faces.append((a,b,b+w,a+w))
faces += [tuple(range(w-1,-1,-1)),tuple(range(h*w,(h+1)*w))]
bpy.ops.wm.read_factory_settings(use_empty=True)
me=bpy.data.meshes.new("Iris_P289_profile_constrained_skin")
me.from_pydata(verts,[],faces);me.update()
bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bad=sum(not e.is_manifold for e in bm.edges);bm.to_mesh(me);bm.free()
assert bad==0
ob=bpy.data.objects.new("Iris_neutral_skin_REVIEW",me);bpy.context.collection.objects.link(ob)
for p in me.polygons:p.use_smooth=True
# UV seam is at the rear, not down the middle of the face.
uv=me.uv_layers.new(name="Iris_atlas")
for p in me.polygons:
    vs=[me.loops[i].vertex_index for i in p.loop_indices]
    u=[((v%w+w//2)%w)/w for v in vs]
    if len(vs)==4 and max(u)-min(u)>.5:u=[a+1 if a<.5 else a for a in u]
    for li,v,uu in zip(p.loop_indices,vs,u):uv.data[li].uv=(uu,1-(v//w)/h)
# Generate an actual embedded image atlas from source pixels, not vertex colors.
# Approximate normal/view weighting and silhouette clamping; the input lighting
# is retained and is NOT a verified de-lit albedo.
N=1536
v,u=np.meshgrid((np.arange(N)+.5)/N,(np.arange(N)+.5)/N,indexing="ij")
yy=top+v*(bottom-top);tt=(u-.5)*2*np.pi
xyz=curve(yy,tt)/scale
x,d=xyz[:,:,0],xyz[:,:,1]
cols=np.zeros((N,N,3));weights=np.zeros((N,N))
for name,angle,center in [("front",0,256),("front45",45,270),("side90",90,295),("back",180,256),("side270",270,217),("front315",315,244)]:
    a=np.deg2rad(angle);cx=center+np.cos(a)*x+np.sin(a)*d
    cy=yy
    lo,hi=edges[name]
    lx=np.interp(cy,rows,lo)+2;hx=np.interp(cy,rows,hi)-2
    inside=(cx>=lx)&(cx<=hx)
    cx=np.clip(cx,np.minimum(lx,hx),np.maximum(lx,hx));cx=np.clip(cx,0,510.999);cy=np.clip(cy,0,510.999)
    ix=cx.astype(int);iy=cy.astype(int);dx=(cx-ix)[:,:,None];dy=(cy-iy)[:,:,None]
    im=images[name]
    rgb=(im[iy,ix]*(1-dx)+im[iy,ix+1]*dx)*(1-dy)+(im[iy+1,ix]*(1-dx)+im[iy+1,ix+1]*dx)*dy
    # Angle convention of the source image: front at 0, left-facing profile 90.
    weight=np.maximum(np.cos(tt+a),0)**8*np.where(inside,1,.08)
    if name in ("front45","front315"):weight*=.18
    cols+=rgb*weight[:,:,None];weights+=weight
atlas=np.clip(cols/np.maximum(weights[:,:,None],1e-9),0,255).astype(np.uint8)
texture=out/"iris_neutral_projected.png";Image.fromarray(atlas).save(texture)
mat=bpy.data.materials.new("Iris projected skin REVIEW");mat.use_nodes=True
bs=mat.node_tree.nodes.get("Principled BSDF")
bs.inputs["Roughness"].default_value=.53
img=bpy.data.images.load(str(texture.resolve()));img.pack()
tex=mat.node_tree.nodes.new("ShaderNodeTexImage");tex.image=img
mat.node_tree.links.new(tex.outputs["Color"],bs.inputs["Base Color"]);me.materials.append(mat)
scene=bpy.context.scene
scene.render.engine="BLENDER_EEVEE_NEXT" if bpy.app.version >= (4,2,0) else "BLENDER_EEVEE"
scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=92
scene.world=bpy.data.worlds.new("ReviewWorld");scene.world.use_nodes=True
scene.world.node_tree.nodes.get("Background").inputs[0].default_value=(.22,.22,.22,1)
scene.world.node_tree.nodes.get("Background").inputs[1].default_value=.6
scene.view_settings.view_transform="Standard"
target=Vector((0,-.012,.13))
for name,pos,power,size in [("Key",(-.35,-.55,.55),18,.55),("Fill",(.45,-.35,.28),9,.5),("Rim",(.2,.45,.4),12,.4)]:
    l=bpy.data.lights.new(name,"AREA");l.energy=power;l.shape="DISK";l.size=size
    o=bpy.data.objects.new(name,l);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(target-o.location).to_track_quat("-Z","Y").to_euler()
camera=bpy.data.cameras.new("Review");camera.type="ORTHO";camera.ortho_scale=.36
cam=bpy.data.objects.new("Review",camera);scene.collection.objects.link(cam);scene.camera=cam
renders=[]
for a in (0,45,90,180,270,315):
    t=math.radians(a);cam.location=(math.sin(t)*.85,-math.cos(t)*.85,.13)
    cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    p=out/f"view_{a:03d}.jpg";scene.render.filepath=str(p.resolve());bpy.ops.render.render(write_still=True);renders.append(p)
sheet=Image.new("RGB",(3*640,2*640))
for i,p in enumerate(renders):
    with Image.open(p) as im:sheet.paste(im,(i%3*640,i//3*640))
sheet.save(out/"iris_P289_neutral_review.jpg",quality=94)
blend=out/"iris_P289_neutral.blend";bpy.ops.wm.save_as_mainfile(filepath=str(blend.resolve()))
# This is explicitly a non-release interim neutral GLB.
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
glb=out/"iris_P289_NEUTRAL_INCOMPLETE.glb"
bpy.ops.export_scene.gltf(filepath=str(glb.resolve()),export_format="GLB",use_selection=True)
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(glb.resolve()))
meshes=[o for o in bpy.data.objects if o.type=="MESH"]
assert len(meshes)==1 and meshes[0].data.uv_layers and meshes[0].data.materials
assert any(n.type=="TEX_IMAGE" and n.image for m in meshes[0].data.materials for n in m.node_tree.nodes)
bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()))
audit={"character":"iris","stage":"NEUTRAL_INCOMPLETE","blender_version":bpy.app.version_string,
"source_hashes":manifest["cells"],"vertices":len(verts),"polygons":len(faces),"nonmanifold_edges":bad,
"glb_sha256":hashlib.sha256(glb.read_bytes()).hexdigest(),"glb_bytes":glb.stat().st_size,
"glb_reimported":True,"blend_reopened":True,"uv_image_exported":True,
"calibration_verified":False,"content_gate":False,"releaseApproved":False,
"limitations":["nominal scale and camera fit","no explicit eye or mouth openings","external ears not modeled",
"no hair, rig, expression or mouth animation","projected lighting retained","visual review pending"]}
(out/"audit.json").write_text(json.dumps(audit,indent=2))
print(json.dumps({k:v for k,v in audit.items() if k!="source_hashes"}))
