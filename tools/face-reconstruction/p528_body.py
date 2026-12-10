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
# Single radial field with tangent continuation; no repeated scaling.
def radial_profile(z,theta):
    ring=head_section(float(z));a=(ring[:,:2]-center)*scale
    ang=np.arctan2(a[:,1],a[:,0]);rho=np.linalg.norm(a,axis=1)
    order=np.argsort(ang);ang=ang[order];rho=rho[order]
    return np.interp(theta,ang,rho,period=2*np.pi)
d=p2[:,:2]-bc;theta=np.arctan2(d[:,1],d[:,0]);rr=np.linalg.norm(d,axis=1)
depth=cut-p2[:,2]
r0=radial_profile(join_z,theta);r1=radial_profile(join_z+.012*H,theta)
slope=np.clip((r1-r0)/(.012*H*scale),-.5,.5)
target=np.maximum(r0-slope*np.maximum(depth,0),r0*.8)
t=np.clip(1-depth/.085,0,1);t=t*t*(3-2*t)
desired=rr*(1-t)+target*t
factor=desired/np.maximum(rr,1e-8)
p2[:,:2]=bc+d*factor[:,None]
top=np.abs(depth)<.00001
if top.any():
    overlap=.0004
    rt=radial_profile(join_z+overlap/scale,theta[top])-.00010
    p2[top,:2]=bc+d[top]*(rt/np.maximum(rr[top],1e-8))[:,None]
    p2[top,2]=cut+overlap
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
# Match color at the actual head UVs; transition into torso over 9 cm.
neck_color=np.tile(col,(len(p2),1));neck_sample_count=0
head_mat=skin.data.materials[0] if len(skin.data.materials) else None
if head_mat and head_mat.use_nodes and skin.data.uv_layers.active:
    nt=head_mat.node_tree;pb=next((n for n in nt.nodes if n.type=="BSDF_PRINCIPLED"),None)
    link=pb.inputs["Base Color"].links[0].from_node if pb and pb.inputs["Base Color"].is_linked else None
    ti=link if link and link.type=="TEX_IMAGE" else next((n for n in nt.nodes if n.type=="TEX_IMAGE" and n.image and n.image.colorspace_settings.name=="sRGB"),None)
    if ti and ti.image:
        img=ti.image;W,T=img.size
        if W>0 and T>0:
            hpw=pts(skin);ids=np.flatnonzero(np.abs(hpw[:,2]-cut)<.006)
            uv=skin.data.uv_layers.active.data;lookup={}
            for loop in skin.data.loops:lookup.setdefault(loop.vertex_index,tuple(uv[loop.index].uv))
            ids=np.array([i for i in ids if int(i) in lookup],dtype=int)
            if len(ids)>10:
                ar=np.empty(W*T*4,np.float32);img.pixels.foreach_get(ar);ar=ar.reshape(T,W,4)
                u=np.array([lookup[int(i)] for i in ids])
                colors=ar[np.clip((u[:,1]*(T-1)).astype(int),0,T-1),np.clip((u[:,0]*(W-1)).astype(int),0,W-1),:3]
                if img.colorspace_settings.name=="sRGB" and not img.is_float:
                    colors=np.where(colors<=.04045,colors/12.92,((colors+.055)/1.055)**2.4)
                ang=np.arctan2(hpw[ids,1]-bc[1],hpw[ids,0]-bc[0])
                bins=np.linspace(-np.pi,np.pi,73);mid=(bins[:-1]+bins[1:])*.5
                cc=np.full((len(mid),3),np.nan);k=np.clip(np.searchsorted(bins,ang)-1,0,len(mid)-1)
                for j in np.unique(k):cc[j]=np.median(colors[k==j],axis=0)
                good=np.isfinite(cc[:,0])
                if good.sum()>5:
                    rgb=np.column_stack([np.interp(theta,mid[good],cc[good,i],period=2*np.pi) for i in range(3)])
                    blend=np.clip(1-(cut-p2[:,2])/.09,0,1);blend=blend*blend*(3-2*blend)
                    neck_color=neck_color*(1-blend[:,None])+rgb*blend[:,None]
                    neck_sample_count=len(ids)
if neck_sample_count:
    attr=body.data.color_attributes.new(name="NeckSourceColor",type="FLOAT_COLOR",domain="POINT")
    attr.data.foreach_set("color",np.column_stack((neck_color,np.ones(len(p2)))).astype(np.float32).ravel())
    body.data.color_attributes.active_color=attr
    node=m.node_tree.nodes.new("ShaderNodeVertexColor");node.layer_name=attr.name
    m.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"])
    bs.inputs["Base Color"].default_value=(1,1,1,1)
    if head_mat:
        pbs=next((n for n in head_mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
        if pbs:bs.inputs["Roughness"].default_value=pbs.inputs["Roughness"].default_value
bpy.context.view_layer.update()
# Report actual neck join proximity, not a false watertight claim.
top=p2[p2[:,2]>cut-.0015*height];hneck=pts(skin);hneck=hneck[np.abs(hneck[:,2]-cut)<.003*height]
from scipy.spatial import cKDTree
dist,_=cKDTree(hneck).query(top,workers=2)
report={"source":str(source),"source_sha256":hashlib.sha256(source.read_bytes()).hexdigest(),"body_is_existing_donor_fitted":True,"character_body_dimensions_verified":False,"registered_height_cm":profile["heightCm"],"weight_kg_used":weight,"weight_status":profile["status"]["weightKg"],"weight_is_design_estimate":profile["weightKg"] is None,"target_heads":ratio,"anatomical_head_height_m_estimate":anatomical_H*scale,"achieved_heads_estimate":height_target/(anatomical_H*scale),"chin_detection":"sagittal silhouette slope estimate","body_horizontal_scale":body_width,"body_vertical_scale":body_vertical,"neck_overlap_m":(join_z-hl[2])*scale,"head_scale":scale,"head_to_body_matrix":[list(row) for row in mat],"donor_height_m_units":height,"neck_cut_world":cut,"donor_faces_before":n0,"body_faces_after":len(body.data.polygons),"head_meshes":len(head),"hair_meshes":0,"neck_ring_p95_nearest":float(np.percentile(dist,95)),"neck_ring_max_nearest":float(dist.max()),"watertight_weld":False,"neck_texture_samples":neck_sample_count,"neck_join_method":"single radial slope and UV-sampled neck color; overlap, not weld","body_rig":False,"full_body_height_units":float(max(pts(o)[:,2].max() for o in head)-p2[:,2].min()),"review_only":True}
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
