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
# Anatomical section above the rounded neck cap.
profile=json.loads((Path(__file__).parent/"p528_lucia_profile.json").read_text())
height_target=float(profile["heightCm"])/100
weight=float(profile["weightKg"] if profile["weightKg"] is not None else profile["proposed"]["weightKg"])
ratio=6.5
skin.data.calc_loop_triangles()
hf=np.array([tuple(t.vertices) for t in skin.data.loop_triangles],np.int32)
he=np.unique(np.sort(np.concatenate((hf[:,[0,1]],hf[:,[1,2]],hf[:,[2,0]])),axis=1),axis=0)
def head_section(z):
    a=hp[he[:,0]];b=hp[he[:,1]]
    ok=((a[:,2]<=z)&(b[:,2]>z))|((b[:,2]<=z)&(a[:,2]>z))
    a=a[ok];b=b[ok]
    return a+(b-a)*((z-a[:,2])/(b[:,2]-a[:,2]))[:,None]
join_z=float(hl[2]+.035*H)
bottom=head_section(join_z)
assert len(bottom)>10
# Chin estimated from sagittal silhouette transition below lower lip.
lip=np.concatenate([pts(o) for o in head if o.name.lower().startswith(("upper_lip","lower_lip"))])
lip_z=float(lip[:,2].min())
zs=np.linspace(max(hl[2]+.07*H,lip_z-.20*H),lip_z-.045*H,100)
front=[]
for z in zs:
    hit=hp[(np.abs(hp[:,2]-z)<.006*H)&(np.abs(hp[:,0]-(hl[0]+hh[0])*.5)<.055*H)]
    front.append(float(np.percentile(hit[:,1],3)) if len(hit)>5 else np.nan)
front=np.array(front);good=np.isfinite(front)
assert good.sum()>15
from scipy.ndimage import gaussian_filter1d
front=gaussian_filter1d(np.interp(zs,zs[good],front[good]),2)
chin=float(zs[np.argmin(np.gradient(front,zs))])
anatomical_H=float(hh[2]-chin)
assert .65*H<anatomical_H<.96*H,(chin,anatomical_H,H)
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
scale=(height_target/ratio)/anatomical_H
assert .12<scale<.5,(scale,cut,height)
body_vertical=(height_target-(hh[2]-join_z)*scale)/(cut-lo[2])
bmi=weight/(height_target**2)
body_width=(height_target/height)*float(np.clip(np.sqrt(bmi/21.),.82,1.14))
cut_world=float((cut-lo[2])*body_vertical)
br*=body_width
# Keep approved head and all facial morphs in the same uniform transform.
shift=Vector((float(bc[0]-center[0]*scale),float(bc[1]-center[1]*scale),float(cut_world-join_z*scale)))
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
p2=pts(body);old=p2.copy()
p2[:,:2]=bc+(p2[:,:2]-bc)*body_width
p2[:,2]=(p2[:,2]-lo[2])*body_vertical
cut=cut_world
height=height_target
target=rad*scale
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
# Fit the donor to the actual head surface throughout the overlapping
# neck band, rather than the bounding box of the rounded cap.
d=p2[:,:2]-bc;th=np.arctan2(d[:,1],d[:,0]);rr=np.linalg.norm(d,axis=1)
levels=np.linspace(float(hl[2]+.006*H),join_z,13)
bins=np.linspace(-np.pi,np.pi,121);mid=(bins[1:]+bins[:-1])*.5
profiles=[]
for z in levels:
    ring2=head_section(float(z))
    a=ring2[:,:2]-center;ang=np.arctan2(a[:,1],a[:,0]);rho2=np.linalg.norm(a,axis=1)*scale
    idx=np.clip(np.searchsorted(bins,ang)-1,0,len(mid)-1)
    r2=np.full(len(mid),np.nan)
    for j in np.unique(idx):r2[j]=np.max(rho2[idx==j])
    ok=np.isfinite(r2);assert ok.sum()>12
    profiles.append(gaussian_filter1d(np.interp(mid,mid[ok],r2[ok],period=2*np.pi),.65,mode="wrap"))
zhead=(p2[:,2]-cut)/scale+join_z
zfit=np.clip(zhead,levels[0],levels[-1])
zi=np.clip(np.searchsorted(levels,zfit)-1,0,len(levels)-2)
t=(zfit-levels[zi])/(levels[zi+1]-levels[zi])
angular=np.array([np.interp(th,mid,r2,period=2*np.pi) for r2 in profiles])
ix=np.arange(len(p2));radial=angular[zi,ix]*(1-t)+angular[zi+1,ix]*t
blend=np.clip((p2[:,2]-(cut-.065*height))/(.065*height),0,1)
blend=blend*blend*(3-2*blend)
radial=np.maximum(radial,np.max(angular,axis=0)*np.clip((join_z-zhead)/(.018*H),0,1))
offset=.00065*(1-2*np.clip((zhead-levels[0])/(join_z-levels[0]),0,1))
desired=np.maximum(radial+offset,.001)
factor=1+blend*(desired/np.maximum(rr,1e-6)-1)
p2[:,:2]=bc+d*factor[:,None]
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
top=p2[p2[:,2]>cut-.0015*height];hneck=pts(skin);hneck=hneck[np.abs(hneck[:,2]-cut)<.003*height]
from scipy.spatial import cKDTree
dist,_=cKDTree(hneck).query(top,workers=2)
report={"source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"body_is_existing_donor_fitted":True,"character_body_dimensions_verified":False,"registered_height_cm":profile["heightCm"],"weight_kg_used":weight,"weight_status":profile["status"]["weightKg"],"weight_is_design_estimate":profile["weightKg"] is None,"target_heads":ratio,"anatomical_head_height_m_estimate":anatomical_H*scale,"achieved_heads_estimate":height_target/(anatomical_H*scale),"chin_detection":"sagittal silhouette slope estimate","body_horizontal_scale":body_width,"body_vertical_scale":body_vertical,"neck_overlap_m":(join_z-hl[2])*scale,"head_scale":scale,"donor_height_m_units":height,"neck_cut_world":cut,"donor_faces_before":n0,"body_faces_after":len(body.data.polygons),"head_meshes":len(head),"hair_meshes":0,"neck_ring_p95_nearest":float(np.percentile(dist,95)),"neck_ring_max_nearest":float(dist.max()),"watertight_weld":False,"body_rig":False,"full_body_height_units":float(max(pts(o)[:,2].max() for o in head)-p2[:,2].min()),"review_only":True}
assert abs(report["full_body_height_units"]-height_target)<.002,report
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
