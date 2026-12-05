"""Blender-native provisional UV projection for an ordered ring head cage.
No anatomical/identity approval. Uses actual original pixels, not generated renders.
"""
import bpy,sys,math,json,hashlib,zipfile,io,os,time
from pathlib import Path
import numpy as np
from PIL import Image
from mathutils import Vector
src,review,out,cid=sys.argv[sys.argv.index("--")+1:]
src,review,out=map(Path,(src,review,out));out.mkdir(parents=True,exist_ok=True)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
qa=json.loads((review/"audit.json").read_text())
checkpoint=review/f"{cid}_P300_EDITABLE_INCOMPLETE.blend"
assert sha(src)==qa["source_sha256"] and sha(checkpoint)==qa["checkpoint_sha256"]
assert qa["provisional_four_view_mask_pass"],"neutral contour gate is not ready"
audit={"character":cid,"source_sha256":sha(src),"checkpoint_sha256":sha(checkpoint),"quality_pass":False,"releaseApproved":False,"camera_calibrated":False,"texture_visual_pass":False,"status":"STARTED"}
def save():
    (out/"audit.json").write_text(json.dumps(audit,indent=2))
save()
bpy.ops.wm.open_mainfile(filepath=str(checkpoint))
scene=bpy.context.scene
ob=next(o for o in scene.objects if o.type=="MESH")
me=ob.data
W,H=128,140
assert len(me.vertices)==W*H+1,"unsupported ring topology"
pos=np.array([tuple(v.co) for v in me.vertices],dtype=np.float32)
rings=pos[:-1].reshape(H,W,3)
uv=me.uv_layers.new(name="OriginalViewAtlas")
for poly in me.polygons:
    indices=[me.loops[i].vertex_index for i in poly.loop_indices]
    if len(indices)==W: # closed neck cap, use a small strip at the atlas bottom
        for i in poly.loop_indices:
            k=me.loops[i].vertex_index%W;t=k*2*math.pi/W
            uv.data[i].uv=(.5+.45*math.sin(t),.025+.015*math.cos(t))
        continue
    ks=[v%W for v in indices if v<W*H]
    seam=0 in ks and W-1 in ks
    us=[(W if seam and k==0 else k)/W for k in ks]
    for i in poly.loop_indices:
        n=me.loops[i].vertex_index
        if n==W*H:u,v=sum(us)/len(us),1.
        else:
            j,k=divmod(n,W);u=(W if seam and k==0 else k)/W;v=1-(j+1)/(H+1)
        uv.data[i].uv=(u,v)
# Interpolate the ordered cage into a 2048px UV atlas. The texture resolution
# does not increase the native source-image detail.
N=2048
u=(np.arange(N,dtype=np.float32)+.5)/N*W
j=(np.arange(N,dtype=np.float32)+.5)/N*(H+1)-1
jj=np.clip(j,0,H-1);j0=jj.astype(int);j1=np.minimum(j0+1,H-1)
k0=u.astype(int)%W;k1=(k0+1)%W
a=(u%1)[None,:,None];v=(jj-j0)[:,None,None]
xyz=(rings[j0[:,None],k0[None,:]]*(1-a)+rings[j0[:,None],k1[None,:]]*a)*(1-v)+(rings[j1[:,None],k0[None,:]]*(1-a)+rings[j1[:,None],k1[None,:]]*a)*v
top=np.clip(-j,0,1)[:,None,None];xyz=xyz*(1-top)+pos[-1]*top
x,y,z=xyz.transpose(2,0,1)
theta=u/W*2*np.pi
acc=np.zeros((N,N,3),dtype=np.float32);weights=np.zeros((N,N),dtype=np.float32)
centers={0:256,90:278,180:256,270:234};scale=.00065
coverage={}
with zipfile.ZipFile(src) as zp:
    for deg,name,orient in [(0,"front",np.cos(theta)),(90,"side90",np.sin(theta)),(180,"back",-np.cos(theta)),(270,"side270",-np.sin(theta))]:
        raw=Image.open(io.BytesIO(zp.read(f"candidate/{cid}/01_bald/{name}.png"))).convert("RGB").resize((512,512))
        rgb=np.asarray(raw,dtype=np.float32)/255
        mask=np.asarray(Image.open(review/f"reference_mask_{deg:03}.png").convert("L"))>127
        angle=math.radians(deg)
        xx=centers[deg]+(math.cos(angle)*x+math.sin(angle)*y)/scale
        yy=420-z/scale
        xi=np.clip(np.rint(xx).astype(int),0,511);yi=np.clip(np.rint(yy).astype(int),0,511)
        valid=(xx>=0)&(xx<511)&(yy>=0)&(yy<400)&mask[yi,xi]
        w=(np.maximum(orient,0)[None,:]**6)*valid
        # Bilinear sampling of original RGB pixels.
        ix=np.clip(np.floor(xx).astype(int),0,510);iy=np.clip(np.floor(yy).astype(int),0,510)
        fx=np.clip(xx-ix,0,1)[...,None];fy=np.clip(yy-iy,0,1)[...,None]
        c=(rgb[iy,ix]*(1-fx)+rgb[iy,ix+1]*fx)*(1-fy)+(rgb[iy+1,ix]*(1-fx)+rgb[iy+1,ix+1]*fx)*fy
        acc+=c*w[...,None];weights+=w
        coverage[str(deg)]=float(np.mean(w>0))
fallback=np.array([.66,.49,.43],dtype=np.float32)
good=weights>1e-6
tex=np.where(good[...,None],acc/np.maximum(weights[...,None],1e-6),fallback)
# The lower neck outside the segmentation is deliberately marked as estimated.
# No fake PBR normal map and no claim of shadow-free albedo.
path=out/"original_projection_2048.png"
Image.fromarray(np.clip(tex*255,0,255).astype(np.uint8),"RGB").save(path)
im=bpy.data.images.load(str(path));im.pack()
mat=bpy.data.materials.new("Provisional original image projection");mat.use_nodes=True
nt=mat.node_tree;bs=nt.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.78
bs.inputs["Specular IOR Level"].default_value=.22
node=nt.nodes.new("ShaderNodeTexImage");node.image=im
uvnode=nt.nodes.new("ShaderNodeUVMap");uvnode.uv_map=uv.name
nt.links.new(uvnode.outputs["UV"],node.inputs["Vector"]);nt.links.new(node.outputs["Color"],bs.inputs["Base Color"])
me.materials.clear();me.materials.append(mat)
# Retain all source images and the neutral checkpoint. Set distinct review camera.
scene.render.film_transparent=False;scene.render.engine="CYCLES";scene.cycles.samples=64;scene.cycles.use_denoising=False
scene.view_settings.view_transform="AgX"
scene.view_settings.exposure=-.25
scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="JPEG"
cam=scene.camera;assert cam is not None
active_lights=[obj for obj in scene.objects if obj.type=="LIGHT" and not obj.hide_render]
assert len(active_lights)==3,"expected exactly three active review lights"
audit["active_review_lights"]=[o.name for o in active_lights]
blend=out/f"{cid}_textured_INCOMPLETE.blend"
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(blend))
audit.update(status="UV_PROJECTION_CREATED",texture_sha256=sha(path),texture_size=[N,N],projection_coverage=float(good.mean()),view_coverage=coverage,blend_sha256=sha(blend),remaining=["certified camera and visible landmarks","illumination removal and seam inspection","ears/eyes/mouth/teeth","independent hair and rig","all actions and regression"])
save()
sheet=Image.new("RGB",(2048,1024))
deadline=float(os.environ.get("FACE_DEADLINE_MONOTONIC",time.monotonic()+1800))
for i,deg in enumerate((0,90,180,270)):
    if time.monotonic()+30>=deadline:break
    t=math.radians(deg);right=Vector((math.cos(t),math.sin(t),0))
    center=right*((256-centers[deg])*scale)+Vector((0,0,(420-256)*scale))
    cam.location=center+Vector((math.sin(t)*.85,-math.cos(t)*.85,0))
    cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
    img=out/f"texture_{deg:03}.jpg";scene.render.filepath=str(img)
    bpy.ops.render.render(write_still=True)
    with Image.open(img) as p:sheet.paste(p,(i*512,0))
    with Image.open(review/f"overlay_{qa['selected']}_{deg:03}.jpg") as p:sheet.paste(p,(i*512,512))
    sheet.save(out/f"{cid}_texture_review.jpg",quality=93)
    audit["render_count"]=i+1;save()
bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
g=out/f"{cid}_textured_INCOMPLETE.glb"
bpy.ops.export_scene.gltf(filepath=str(g),export_format="GLB",use_selection=True,export_apply=True)
audit["glb_sha256"]=sha(g);save()
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(g))
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert len(meshes)==1 and meshes[0].data.uv_layers
assert any(n.type=="TEX_IMAGE" and n.image for m in meshes[0].data.materials if m and m.use_nodes for n in m.node_tree.nodes)
audit.update(glb_reimported=True,status="TEXTURE_REVIEW_INCOMPLETE");save()
print("TEXTURE AUDIT",json.dumps(audit),flush=True)
