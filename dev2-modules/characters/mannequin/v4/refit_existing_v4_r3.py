"""Refit verified V4 R2 Blender source; stable local refinement + live morphs.
blender -b candidate.blend -P refit_existing_v4_r3.py -- output_directory
"""
import bpy,sys,json,hashlib,collections
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from face_anatomy_v4 import frame_fields,displacement,oral_fields
from face_micro_v4 import audit
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
def coords(o):return np.array([v.co[:] for v in o.data.vertices],dtype=np.float64)
def fs(o):return [tuple(f.vertices) for f in o.data.polygons]
def readkey(k):
    a=np.empty(len(k.data)*3,dtype=np.float32);k.data.foreach_get("co",a);return a.reshape(-1,3)
def setkey(k,a):k.data.foreach_set("co",np.asarray(a,dtype=np.float32).ravel())
def conn(faces,vcount):
    edges=collections.Counter(tuple(sorted((f[i-1],f[i]))) for f in faces for i in range(len(f)))
    adj=[[] for _ in range(vcount)]
    for a,b in edges:adj[a].append(b);adj[b].append(a)
    seen=set();stack=[0]
    while stack:
        a=stack.pop()
        if a in seen:continue
        seen.add(a);stack.extend(adj[a])
    return {"vertices":vcount,"faces":len(faces),"quads":sum(len(f)==4 for f in faces),
        "triangles":sum(len(f)==3 for f in faces),"boundary_edges":sum(v==1 for v in edges.values()),
        "nonmanifold_edges":sum(v>2 for v in edges.values()),"connected_vertices":len(seen),
        "triangulated_faces":sum(len(f)-2 for f in faces)}
def refine(obj,selected):
    old=obj.data;ps=coords(obj);faces=fs(obj);n=len(ps)
    if any(len(f)!=4 for f in faces):raise ValueError("expected connected source quad cage")
    selected=set(selected)
    # Every old vertex survives with exactly the same index. A split edge is
    # shared by both incident faces; only transition faces need triangle fans.
    stencils=[([i],[1.]) for i in range(n)]
    def point(ids):
        i=len(stencils);stencils.append((list(ids),[1/len(ids)]*len(ids)));return i
    edges={}
    for j in sorted(selected):
        f=faces[j]
        for a,b in zip(f,f[1:]+f[:1]):
            e=tuple(sorted((a,b)))
            if e not in edges:edges[e]=point(e)
    newfaces=[];source=[];corner_weights=[]
    def append(f,j,c):newfaces.append(tuple(f));source.append(j);corner_weights.append(c)
    for j,f in enumerate(faces):
        mids=[edges.get(tuple(sorted((f[i],f[(i+1)%4])))) for i in range(4)]
        corners=[np.eye(4)[i] for i in range(4)]
        edgeuv=[(corners[i]+corners[(i+1)%4])/2 for i in range(4)]
        centeruv=np.ones(4)/4
        if j in selected:
            c=point(f)
            for i in range(4):
                append([f[i],mids[i],c,mids[i-1]],j,[corners[i],edgeuv[i],centeruv,edgeuv[i-1]])
        elif any(m is not None for m in mids):
            c=point(f);ring=[];uv=[]
            for i in range(4):
                ring.append(f[i]);uv.append(corners[i])
                if mids[i] is not None:ring.append(mids[i]);uv.append(edgeuv[i])
            for i in range(len(ring)):append([ring[i],ring[(i+1)%len(ring)],c],j,[uv[i],uv[(i+1)%len(ring)],centeruv])
        else:append(f,j,corners)
    idx=np.zeros((len(stencils),4),dtype=np.int32);w=np.zeros((len(stencils),4),dtype=np.float32)
    for i,(ii,ww) in enumerate(stencils):idx[i,:len(ii)]=ii;w[i,:len(ww)]=ww
    def interp(a):return np.sum(a[idx]*w[:,:,None],axis=1)
    prev=conn(faces,n);after=conn(newfaces,len(stencils));print("TOPOLOGY",obj.name,prev,after,flush=True)
    if after["nonmanifold_edges"]!=prev["nonmanifold_edges"] or after["boundary_edges"]!=prev["boundary_edges"] or (prev["connected_vertices"]==n and after["connected_vertices"]!=len(stencils)):raise ValueError("refinement topology changed manifold status")
    mesh=bpy.data.meshes.new(old.name+"_R3");mesh.from_pydata(interp(ps).tolist(),[],newfaces);mesh.update()
    for mat in old.materials:mesh.materials.append(mat)
    for poly,j in zip(mesh.polygons,source):poly.material_index=old.polygons[j].material_index;poly.use_smooth=old.polygons[j].use_smooth
    # Interpolate each face's own UV corner data separately across seams.
    for uv in old.uv_layers:
        uvnew=mesh.uv_layers.new(name=uv.name)
        for poly,j,cw in zip(mesh.polygons,source,corner_weights):
            arr=np.array([uv.data[i].uv[:] for i in old.polygons[j].loop_indices]);values=np.asarray(cw)@arr
            for i,val in zip(poly.loop_indices,values):uvnew.data[i].uv=val
    if old.uv_layers.active:mesh.uv_layers.active_index=old.uv_layers.active_index
    groups=[v.name for v in obj.vertex_groups]
    weights=[{g.group:g.weight for g in v.groups} for v in old.vertices]
    old_keys=old.shape_keys
    # Keep group ordering and bind modifier/parent; replace only mesh datablock.
    obj.data=mesh
    obj.vertex_groups.clear()
    for name in groups:obj.vertex_groups.new(name=name)
    for i,(ids,coeff) in enumerate(stencils):
        a=collections.defaultdict(float)
        for vid,c in zip(ids,coeff):
            for g,weight in weights[vid].items():a[g]+=c*weight
        top=sorted(a.items(),key=lambda q:(-q[1],q[0]))[:4];total=sum(x[1] for x in top)
        if total<=0:raise ValueError("unbound refined vertex")
        for g,weight in top:obj.vertex_groups[g].add([i],weight/total,'REPLACE')
    retained=[]
    if old_keys:
        for k in old_keys.key_blocks:
            new=obj.shape_key_add(name=k.name,from_mix=False)
            setkey(new,interp(readkey(k)))
            new.slider_min=k.slider_min;new.slider_max=k.slider_max;new.value=k.value
            retained.append(k.name)
        for k in old_keys.key_blocks:
            if k.relative_key:obj.data.shape_keys.key_blocks[k.name].relative_key=obj.data.shape_keys.key_blocks[k.relative_key.name]
    mesh.update()
    # Numerical proof of identity of all retained original vertices and keys.
    err=np.max(np.abs(coords(obj)[:n]-ps))
    keyerr=max((np.max(np.abs(readkey(obj.data.shape_keys.key_blocks[k.name])[:n]-readkey(k))) for k in old_keys.key_blocks),default=0) if old_keys else 0
    if err>2e-6 or keyerr>2e-6:raise ValueError("old source vertex/morph changed")
    return {"before":prev,"after":after,"selected_source_faces":len(selected),"old_vertex_error_m":float(err),"retained_morph_error_m":float(keyerr),"old_keys_including_basis":len(retained),
            "topology_sha256":hashlib.sha256(repr(newfaces).encode()).hexdigest()}

def tri_prepare(p,faces):
    t=np.asarray([(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)],dtype=int)
    def cross(a):
        q=a[t];return np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0])
    a=cross(p);mag=np.linalg.norm(a,axis=1);active=mag>1e-11
    def check(b):
        q=cross(b);ratio=np.linalg.norm(q[active],axis=1)/mag[active]
        return int(np.count_nonzero(np.sum(a[active]*q[active],axis=1)<0)),float(ratio.min())
    return check

body=bpy.data.objects["ContinuousBody"];rig=next(o for o in bpy.data.objects if o.type=="ARMATURE")
eyes=np.array([rig.data.bones["eye."+s].head_local[:] for s in ("L","R")]);mid=eyes.mean(0);ipd=np.linalg.norm(eyes[0]-eyes[1])
oral=np.concatenate([coords(bpy.data.objects[x]) for x in ("UpperTeeth","LowerTeeth")])
u,fields=frame_fields(coords(body),eyes,oral)
# Refine actual feature support rather than the whole head/body. Include one ring.
points=coords(body);faces=fs(body);centers=np.array([points[list(f)].mean(0) for f in faces])
selected=set()
for field in fields.values():
    for c in field["centers"]:
        d=np.sum(((centers-c)/(field["radii"]*1.20))**2,axis=1);selected.update(np.flatnonzero(d<1.0).tolist())
report={"source":"R2 verified candidate.blend","ipd_m":float(u),"approved":False,"topology":{}, "controls":{},"tests":{}}
report["topology"][body.name]=refine(body,selected)
# Tongue original is quads; teeth proxy has mixed polygons, preserve it for this revision.
tongue=bpy.data.objects["Tongue"]
if all(len(f)==4 for f in fs(tongue)):report["topology"][tongue.name]=refine(tongue,range(len(tongue.data.polygons)))
p=coords(body); check=tri_prepare(p,fs(body))
# Reference is a quality guide, not source identity. Neutral conservative
# changes to demonstrate actual crease/orbit/contour geometry in the GLB.
preset={}
for side in ("L","R"):
    preset.update({"eye_"+side+"_tear_bag_volume":.48,"eye_"+side+"_tear_trough_depth":.36,
      "eye_"+side+"_upper_lid_volume":.24,"eye_"+side+"_upper_lid_fold_depth":.27,
      "eye_"+side+"_outer_canthus_lift":.35,"nose_"+side+"_ala_width":-.32,
      "crease_"+side+"_nasolabial_depth":.19,"crease_"+side+"_nasolabial_ridge":.24,
      "contour_"+side+"_malar_volume":.6,"contour_"+side+"_jawline_width":-.62,
      "contour_"+side+"_chin_width":-.24,"mouth_"+side+"_upper_vermilion":.24,
      "mouth_"+side+"_lower_vermilion":.35,"mouth_"+side+"_corner_height":.12})
preset.update({"nose_dorsum_projection":.55,"nose_tip_projection":-.2,"mouth_philtral_groove":.24,
  "mouth_upper_lip_close":.55,"mouth_lower_lip_close":.55,"mouth_labiomental_crease":.25,"chin_projection":.15})
def safe(d,checker):
    rev,ratio=checker(d);return rev==0 and ratio>.30
deltas={};limits={}
for name,field in fields.items():
    d=displacement(p,field,1.0)
    support=int(np.count_nonzero(np.linalg.norm(d,axis=1)>1e-7)); 
    if support<8:raise ValueError(f"inadequate anatomical sampling {name} {support}")
    limit=field["limit"]
    while not (safe(p+d*limit,check) and safe(p-d*limit,check)):
        limit*=.75
        if limit<.1:raise ValueError("unsafe even at .1mm "+name)
    limits[name]=limit;deltas[name]=d
    report["controls"][name]={"region":field["region"],"min_mm":-limit,"max_mm":limit,"step_mm":.05,
        "support_vertices":support,"anchors_m":field["centers"].tolist(),"targets":[name+"__POS",name+"__NEG"],"nodes":[body.name]+list(field["accessories"])}
base=sum((deltas[k]*np.clip(v,-limits[k]*.5,limits[k]*.5) for k,v in preset.items()),np.zeros_like(p))
# Keep the demonstrated neutral composite conservative; its exact values are recorded.
for k in preset:preset[k]=float(np.clip(preset[k],-limits[k]*.5,limits[k]*.5))
while not safe(p+base,check):
    base*=.5;preset={k:v*.5 for k,v in preset.items()}
after=p+base;checkafter=tri_prepare(after,fs(body))
# Verify directional extremes at the actual exported neutral.
for k,d in deltas.items():
    lim=limits[k]
    while not(safe(after+d*lim,checkafter) and safe(after-d*lim,checkafter)):
        lim*=.75
        if lim<.08:raise ValueError("unsafe neutral morph "+k)
    limits[k]=lim;report["controls"][k].update(min_mm=-lim,max_mm=lim,preset_mm=preset.get(k,0.))
def bake(obj,offset):
    if not obj.data.shape_keys:obj.shape_key_add(name="Basis",from_mix=False)
    for k in obj.data.shape_keys.key_blocks:setkey(k,readkey(k)+offset)
    obj.data.vertices.foreach_set("co",np.asarray(readkey(obj.data.shape_keys.key_blocks[0]),dtype=np.float32).ravel())
    obj.data.update()
def add_pair(obj,name,delta):
    basis=readkey(obj.data.shape_keys.key_blocks[0])
    for label,sign in (("POS",1),("NEG",-1)):
        k=obj.shape_key_add(name=name+"__"+label,from_mix=False);setkey(k,basis+sign*delta);k.slider_min=0;k.slider_max=1;k.value=0
bake(body,base)
for k,d in deltas.items():add_pair(body,k,d*limits[k])
# Use same fields for the attached lash and brow geometry; keep independent eyes/hair.
for obj in [o for o in bpy.data.objects if o.name.startswith(("Lashes_","Eyebrow_"))]:
    keys=[k for k,f in fields.items() if obj.name in f["accessories"]]
    if not keys:continue
    q=coords(obj);qds={k:displacement(q,fields[k],1.) for k in keys}
    bake(obj,sum((qds[k]*preset.get(k,0.) for k in keys),np.zeros_like(q)))
    for k,d in qds.items():
        if np.max(np.abs(d))>1e-7:add_pair(obj,k,d*limits[k])
        else:report["controls"][k]["nodes"].remove(obj.name)
for name in ("UpperTeeth","LowerTeeth","Tongue"):
    o=bpy.data.objects[name];q=coords(o);c=tri_prepare(q,fs(o))
    # Setback reduces the overly conspicuous white line at neutral.
    offset=np.tile((0,.00065 if name!="Tongue" else 0,0),(len(q),1));bake(o,offset)
    qq=q+offset;c=tri_prepare(qq,fs(o))
    for k,d in oral_fields(q,name).items():
        d=d*.001;lim=1.5
        while not(safe(qq+d*lim,c) and safe(qq-d*lim,c)):
            lim*=.75
            if lim<.08:raise ValueError("oral field unsafe "+k)
        add_pair(o,k,d*lim)
        report["controls"][k]={"region":"oral","min_mm":-lim,"max_mm":lim,"step_mm":.05,"nodes":[name],
             "targets":[k+"__POS",k+"__NEG"],"support_vertices":int(np.count_nonzero(np.linalg.norm(d,axis=1)>1e-7))}
rng=np.random.default_rng(3028);combo=[]
for i in range(12):
    # Per-control signed sample only, not proof of every simultaneous extreme.
    v=sum((deltas[k]*limits[k]*rng.uniform(-.18,.18) for k in deltas),np.zeros_like(p))
    r,a=checkafter(after+v);combo.append({"reversed":r,"min_area_ratio":a})
    if r or a<=.25:raise ValueError("combined sample invalid")
report["tests"]={"signed_individual_extremes":2*len(report["controls"]),"combined_samples":combo,
  "neutral":audit(p,after,fs(body)),"body_morphs":len(body.data.shape_keys.key_blocks)-1,"bones":len(rig.data.bones),
  "body_weights_max":max(len(v.groups) for v in body.data.vertices),
  "body_weights_max_normalization_error":max(abs(sum(g.weight for g in v.groups)-1) for v in body.data.vertices)}
report["tests"]["neutral"]["controls"]=len(fields)
report["neutral_preset_mm"]=preset;report["notes"]=["New landmark fields are local skin displacement, not image identity fit.",
 "Existing teeth are a proxy arch; independent tooth crowns, anatomical occlusion and full motion collision QA remain pending.",
 "No all-extreme combination, expression/contact, mobile or visual approval. Hair unchanged."]
(out/"face_anatomy_schema.json").write_text(json.dumps(report,indent=2))
print("EXPORT",len(report["controls"]),report["tests"],flush=True)
bpy.ops.export_scene.gltf(filepath=str(out/"mannequin_v4_r3_anatomy_lod0.glb"),export_format="GLB",export_skins=True,export_animations=False,export_morph=True,export_morph_normal=False,export_morph_tangent=False,export_try_sparse_sk=True,export_try_omit_sparse_sk=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/"candidate.blend"))
