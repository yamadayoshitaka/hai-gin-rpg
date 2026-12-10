"""P528 hair-free full-body fit, diagnostic donor anatomy.
No inferred identity-specific height or body dimensions are asserted."""
import bpy,bmesh,numpy as np,json,math,struct,hashlib
from mathutils import Matrix,Vector
from pathlib import Path
from PIL import Image
O=Path("work/p528")
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(O/"P528_full_face_motion.glb"))
head=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert head and not any("hair_" in o.name.lower() for o in head)
def pts(o):
    return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],np.float32)
skin=max([o for o in head if "skin" in o.name.lower()],key=lambda o:len(o.data.vertices))
hp=pts(skin);hl,hh=hp.min(0),hp.max(0);H=float(hh[2]-hl[2])
assert .7<H<1.3
# Determine the real lowest neck perimeter from the approved head.
bottom=hp[hp[:,2]<hl[2]+.004*H]
assert len(bottom)>10
center=(bottom[:,:2].min(0)+bottom[:,:2].max(0))*.5
rad=np.ptp(bottom[:,:2],axis=0)*.5
assert np.all(rad>.025*H),(rad,H)
before=set(bpy.data.objects)
source=Path("assets/master-sources/blender/realistic-body-female.glb")
bpy.ops.import_scene.gltf(filepath=str(source))
donors=[o for o in bpy.context.scene.objects if o not in before and o.type=="MESH"]
body=max(donors,key=lambda o:len(o.data.vertices))
for o in donors:
    if o!=body:bpy.data.objects.remove(o,do_unlink=True)
p=pts(body);lo,hi=p.min(0),p.max(0);height=float(hi[2]-lo[2])
assert height>.8
body.data.transform(body.matrix_world);body.matrix_world=Matrix.Identity(4);body.data.update()
# Actual triangle-edge/plane intersections rather than nearest vertex rows.
body.data.calc_loop_triangles()
f=np.array([tuple(q.vertices) for q in body.data.loop_triangles],np.int32)
edges=np.unique(np.sort(np.concatenate((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]])),axis=1),axis=0)
def section(z):
    a=p[edges[:,0]];b=p[edges[:,1]]
    ok=((a[:,2]<=z)&(b[:,2]>z))|((b[:,2]<=z)&(a[:,2]>z))
    a=a[ok];b=b[ok];t=(z-a[:,2])/(b[:,2]-a[:,2])
    return a+(b-a)*t[:,None]
candidates=[]
for z in np.linspace(lo[2]+.79*height,lo[2]+.865*height,51):
    s=section(z)
    if len(s)<10:continue
    ext=np.ptp(s[:,:2],axis=0)
    if ext[0]>.18*height or ext[1]>.18*height:continue
    candidates.append((float(ext.prod()),float(z),s))
assert candidates,"no anatomical neck cross section"
_,cut,ring=min(candidates,key=lambda x:x[0]);bc=(ring[:,:2].min(0)+ring[:,:2].max(0))*.5
br=np.ptp(ring[:,:2],axis=0)*.5
scale=(hi[2]-cut)/H
assert .12<scale<.5,(scale,cut,height)
# Keep approved head and all facial morphs in the same uniform transform.
shift=Vector((float(bc[0]-center[0]*scale),float(bc[1]-center[1]*scale),float(cut-hl[2]*scale)))
mat=Matrix.Translation(shift)@Matrix.Scale(scale,4)
worlds={o:o.matrix_world.copy() for o in head}
for o in head:
    o.parent=None;o.matrix_world=mat@worlds[o]
# Remove the donor head including the eyes. Interpolate UVs at the cut.
bm=bmesh.new();bm.from_mesh(body.data);n0=len(bm.faces)
bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=1e-7,plane_co=Vector((0,0,cut)),plane_no=Vector((0,0,1)),clear_outer=True,clear_inner=False)
bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=1e-6)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bm.to_mesh(body.data);bm.free();body.data.update()
# Match upper donor neck to the real head neck perimeter, smoothly tapering
# the adjustment down to the shoulders. A short overlap is diagnostic only.
p2=pts(body);old=p2.copy();target=rad*scale
g=np.clip((p2[:,2]-(cut-.09*height))/(.09*height),0,1);g=g*g*(3-2*g)
p2[:,:2]=bc+(p2[:,:2]-bc)*(1+g[:,None]*(target/np.maximum(br,1e-6)-1))
# Fit the actual polar cross section to the head ring, not just an ellipse.
theta=np.arctan2(bottom[:,1]-center[1],bottom[:,0]-center[0])
rho=np.linalg.norm(bottom[:,:2]-center,axis=1)*scale
bins=np.linspace(-np.pi,np.pi,121);mid=(bins[1:]+bins[:-1])*.5
ids=np.clip(np.searchsorted(bins,theta)-1,0,len(mid)-1)
r=np.full(len(mid),np.nan)
for i in np.unique(ids):r[i]=np.median(rho[ids==i])
good=np.isfinite(r)
if good.sum()>12:
    r=np.interp(mid,mid[good],r[good],period=2*np.pi)
    from scipy.ndimage import gaussian_filter1d
    r=gaussian_filter1d(r,1.3,mode="wrap")
    d=p2[:,:2]-bc;th=np.arctan2(d[:,1],d[:,0]);rr=np.linalg.norm(d,axis=1)
    desired=np.interp(th,mid,r,period=2*np.pi)
    w=np.clip((p2[:,2]-cut+.035*height)/(.035*height),0,1)**2
    factor=1+w*(desired/np.maximum(rr,1e-6)-1)
    assert factor.shape==(len(d),) and np.isfinite(factor).all()
    p2[:,:2]=bc+d*factor[:,None]
# Very small overlap avoids a visible background crack at the plane.
p2[:,2]+=g*.0005*height
body.data.vertices.foreach_set("co",p2.astype(np.float32).ravel());body.data.update()
body.name="P528_body_neutral_base";body.data.name=body.name
for q in body.data.polygons:q.use_smooth=True
# Sample source skin hue. The donor is a neutral, untextured prototype.
manifest=json.loads((O/"face_input/native/candidate_manifest.json").read_text())
r=manifest["slots"]["assy/front"];im=np.array(Image.open(O/"face_input/native"/r["path"]).convert("RGB"),float)/255
rr,gg,bb=im[:,:,0],im[:,:,1],im[:,:,2];mask=(rr>gg+.025)&(gg>bb+.005)&(rr>.4)&(rr<.98)&(gg>.28)
col=np.median(im[mask],axis=0) if mask.sum()>100 else np.array([.78,.61,.56])
col=np.where(col<=.04045,col/12.92,((col+.055)/1.055)**2.4)
m=bpy.data.materials.new("P528_body_source_skin_estimate");m.use_nodes=True
bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*col,1);bs.inputs["Roughness"].default_value=.72;bs.inputs["Specular IOR Level"].default_value=.25
body.data.materials.clear();body.data.materials.append(m)
bpy.context.view_layer.update()
# Report actual neck join proximity, not a false watertight claim.
top=p2[p2[:,2]>cut-.0015*height];hneck=pts(skin);hneck=hneck[hneck[:,2]<cut+.002*height]
from scipy.spatial import cKDTree
dist,_=cKDTree(hneck).query(top,workers=2)
report={"source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"body_is_existing_donor_fitted":True,"character_body_dimensions_verified":False,"head_scale":scale,"donor_height_m_units":height,"neck_cut_world":cut,"donor_faces_before":n0,"body_faces_after":len(body.data.polygons),"head_meshes":len(head),"hair_meshes":0,"neck_ring_p95_nearest":float(np.percentile(dist,95)),"neck_ring_max_nearest":float(dist.max()),"watertight_weld":False,"body_rig":False,"full_body_height_units":float(max(pts(o)[:,2].max() for o in head)-p2[:,2].min()),"review_only":True}
(O/"P528_body_audit.json").write_text(json.dumps(report,indent=2))
bpy.ops.object.select_all(action="DESELECT")
for o in head+[body]:o.select_set(True)
bpy.context.view_layer.objects.active=body
bpy.ops.export_scene.gltf(filepath=str(O/"P528_bald_full_body.glb"),export_format="GLB",use_selection=True,export_animations=True,export_morph=True,export_morph_normal=True)
with (O/"P528_bald_full_body.glb").open("rb") as g:
    magic,ver,length=struct.unpack("<4sII",g.read(12));n,tag=struct.unpack("<I4s",g.read(8));j=json.loads(g.read(n))
assert magic==b"glTF" and ver==2
names={n for m in j["meshes"] for n in m.get("extras",{}).get("targetNames",[])}
assert set("AIUEOM")<=names and "blink" in names
assert any("P528_body_neutral_base" in m.get("name","") for m in j["meshes"])
print("P528_BODY_COMPLETE",report,flush=True)
