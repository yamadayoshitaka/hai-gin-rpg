"""P271: source-derived cross-section head experiment in Blender; no donor GLB.
Not a P245-equivalent finished head. No anatomy or expression approval."""
import bpy, math, sys, json, hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from mathutils import Vector

source,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
raw=source.read_bytes()
assert hashlib.sha256(raw).hexdigest()=="1642ae994cc42e39a276c405ab8f125d5a6e99901ade0a26a8e75406945adce4"
im=Image.open(source).convert("RGB")
assert im.size==(1536,1024)
angles=[0,45,90,180,270,315]
views=[np.asarray(im.crop((i%3*512,i//3*512,(i%3+1)*512,(i//3+1)*512))).copy() for i in range(6)]
masks=[]; centers=[]; tops=[]
for a in views:
    f=a.astype(float)
    mask=(f[:,:,0]-f[:,:,2]>12)&(f[:,:,0]-f[:,:,1]>5)
    mask[:3]=False; mask[-3:]=False;mask[:,:3]=False;mask[:,-3:]=False
    rows=np.flatnonzero(mask.sum(1)>15)
    top=int(rows[0]); tops.append(top)
    xx=np.where(mask[top+10:top+65])[1]
    centers.append(float(np.median(xx)))
    masks.append(mask)
# Each row is measured relative to the crown. Camera scale remains provisional.
def bounds(i,h):
    row=int(round(tops[i]+h))
    xs=np.flatnonzero(masks[i][row])
    if len(xs)<3: raise RuntimeError("Unobserved source row")
    return xs[0]-centers[i],xs[-1]-centers[i]
levels=np.arange(5,405,2,dtype=float)
params=[]
for h in levels:
    l,r=bounds(0,h); l2,r2=bounds(3,h)
    xlo=(l-r2)/2;xhi=(r-l2)/2
    s,t=bounds(2,h);s2,t2=bounds(4,h)
    ylo=(s-t2)/2;yhi=(t-s2)/2
    params.append([(xhi+xlo)/2,(xhi-xlo)/2,(yhi+ylo)/2,(yhi-ylo)/2])
params=np.array(params)
# Smooth the measured section sequence to avoid raster steps, without changing its source.
for _ in range(5):
    params[1:-1]=.2*params[:-2]+.6*params[1:-1]+.2*params[2:]
n=192; verts=[];faces=[]
scale=.00070
for j,(h,(cx,rx,cy,ry)) in enumerate(zip(levels,params)):
    for k in range(n):
        theta=2*math.pi*k/n
        # Smooth elliptical base; local anatomy is not inferred from silhouette alone.
        x=cx+rx*math.cos(theta)
        y=cy+ry*math.sin(theta)
        verts.append((x*scale,y*scale,(levels[-1]-h)*scale))
for j in range(len(levels)-1):
    for k in range(n):
        a=j*n+k;b=j*n+(k+1)%n
        faces.append((a,a+n,b+n,b))
faces.append(tuple(range(n)))
faces.append(tuple((len(levels)-1)*n+k for k in reversed(range(n))))
bpy.ops.wm.read_factory_settings(use_empty=True)
mesh=bpy.data.meshes.new("Iris_source_sections");mesh.from_pydata(verts,[],faces);mesh.update()
assert not mesh.validate()
obj=bpy.data.objects.new("Iris_P271_neutral_section_REVIEW",mesh);bpy.context.collection.objects.link(obj)
bpy.context.view_layer.objects.active=obj;obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT");bpy.ops.mesh.select_all(action="SELECT");bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode="OBJECT")
for p in mesh.polygons:p.use_smooth=True
v=np.array([tuple(q.co) for q in mesh.vertices])/scale
norm=np.array([tuple(q.normal) for q in mesh.vertices])
acc=np.zeros((len(v),3));weights=np.zeros(len(v))
# View-facing color projection with source mask and nearest visible vertex depth.
for i,a in enumerate(angles):
    t=math.radians(a);right=np.array([math.cos(t),math.sin(t),0]);cam=np.array([math.sin(t),-math.cos(t),0])
    uv=np.column_stack((v@right+centers[i],tops[i]+levels[-1]-v[:,2]))
    px=np.rint(uv[:,0]).astype(int);py=np.rint(uv[:,1]).astype(int)
    valid=(px>=0)&(px<512)&(py>=0)&(py<512)
    px=np.clip(px,0,511);py=np.clip(py,0,511)
    valid&=masks[i][py,px]
    depth=v@cam;zb=np.full(512*512,-1e9);idx=py*512+px
    np.maximum.at(zb,idx[valid],depth[valid])
    w=np.maximum(norm@cam,0)**7 * valid * (depth>=zb[idx]-3)
    if a==0:w*=4
    acc+=views[i][py,px]*w[:,None];weights+=w
good=weights>1e-9
rgb=np.tile(np.array([202,160,136],dtype=float),(len(v),1));rgb[good]=acc[good]/weights[good,None]
rgb=np.clip(rgb/255,0,1);linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
col=mesh.color_attributes.new(name="SourceRGB",type="FLOAT_COLOR",domain="POINT")
col.data.foreach_set("color",np.c_[linear,np.ones(len(v))].astype(np.float32).ravel())
mesh.color_attributes.active_color=col
mat=bpy.data.materials.new("Projected_skin_REVIEW");mat.use_nodes=True
nodes=mat.node_tree.nodes;vc=nodes.new("ShaderNodeVertexColor");vc.layer_name=col.name
bs=nodes.get("Principled BSDF");mat.node_tree.links.new(vc.outputs["Color"],bs.inputs["Base Color"]);bs.inputs["Roughness"].default_value=.5
mesh.materials.append(mat)
scene=bpy.context.scene;scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=95
scene.world=bpy.data.worlds.new("ReviewWorld");scene.world.color=(.09,.09,.09)
scene.view_settings.view_transform="Standard"
sh=scene.display.shading;sh.background_type="WORLD";sh.show_shadows=False;sh.show_specular_highlight=False
bpy.ops.object.camera_add();camera=bpy.context.object;camera.data.type="ORTHO";camera.data.ortho_scale=.37;scene.camera=camera
center=Vector((0,0,float(v[:,2].max()*scale/2)))
for mode in ("clay","color"):
    sh.light="STUDIO" if mode=="clay" else "FLAT"
    sh.color_type="SINGLE" if mode=="clay" else "VERTEX"
    sh.single_color=(.68,.65,.61)
    for a in angles:
        t=math.radians(a);camera.location=center+Vector((math.sin(t),-math.cos(t),0));camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str((out/f"{mode}_{a:03}.jpg").resolve());bpy.ops.render.render(write_still=True)
bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
bpy.ops.wm.save_as_mainfile(filepath=str((out/"iris_P271_NEUTRAL_REVIEW.blend").resolve()))
glb=out/"iris_P271_NEUTRAL_REVIEW.glb"
bpy.ops.export_scene.gltf(filepath=str(glb.resolve()),export_format="GLB",use_selection=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(glb.resolve()))
assert any(o.type=="MESH" for o in bpy.data.objects)
report={"stage":"P271_NEUTRAL_SECTION_REVIEW_ONLY","blender_version":bpy.app.version_string,"source_sha256":hashlib.sha256(raw).hexdigest(),"used_images":[{"set":"01_bald","angle":a,"purpose":"source section measurement / multi-view color projection","rect":[i%3*512,i//3*512,(i%3+1)*512,(i//3+1)*512]} for i,a in enumerate(angles)],"vertices":len(verts),"faces":len(faces),"projected_color_fraction":float(good.mean()),"glb_reimported":True,"releaseApproved":False,"limitations":["uncalibrated camera and approximate section surface","oblique images used for color only, not geometry","ears and facial openings not separately reconstructed","no actual P245 parity, hair, expressions, jaw, oral cavity or blink yet"]}
(out/"used_images_and_audit.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report))
