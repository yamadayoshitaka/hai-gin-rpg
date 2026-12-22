"""Bind the reference-derived outer shell to the old 65-bone hierarchy.
Joint centers are inferred from the A-pose design, not anatomical ground truth.
Four-way blended nearest-segment weights; garment topology and facial morphs remain review-only."""
import bpy, json, math, sys, struct, hashlib
from pathlib import Path
from mathutils import Vector
args=list(map(Path,sys.argv[sys.argv.index('--')+1:]));source,canonical,out=args[:3];analysis=args[3] if len(args)>3 else None
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(source))
mesh=next(o for o in bpy.context.scene.objects if o.type=='MESH')
bpy.context.view_layer.objects.active=mesh;mesh.select_set(True)
bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
minz=min(v.co.z for v in mesh.data.vertices);maxz=max(v.co.z for v in mesh.data.vertices)
height=1.75;scale=height/(maxz-minz)
for v in mesh.data.vertices:v.co=(v.co-Vector((0,0,minz)))*scale
# Project observed source colors only where a source silhouette supports the pixel.
# Choose by surface normal instead of averaging all four backgrounds.
if analysis:
 import numpy as np
 m=json.loads((analysis/'analysis.json').read_text())
 config=json.loads((analysis/'input.json').read_text());n=config['settings']['resolution']
 span=n-1-2*max(4,round(n*.04));center=(n-1)/2;ground=n-1-max(4,round(n*.04))
 # Original pre-normalization coordinates retained by inverse transform.
 coords=np.array([tuple(v.co) for v in mesh.data.vertices],dtype=float)/scale;coords[:,2]+=minz
 normals=np.array([tuple(v.normal) for v in mesh.data.vertices],dtype=float)
 gx=center-coords[:,0]*span/height;gy=center+coords[:,1]*span/height;gz=ground-coords[:,2]*span/height
 values=[];weights=[]
 for view,u,norm in [('front',gx,normals[:,1]),('back',n-1-gx,-normals[:,1]),('right',gy,normals[:,0]),('left',n-1-gy,-normals[:,0])]:
  obs=m['views'][view]['projection'];img=bpy.data.images.load(str(analysis/'analysis'/(view+'_native.png')),check_existing=True)
  w,h=img.size;dat=np.array(img.pixels[:],dtype=np.float32).reshape(h,w,4)[::-1]
  xx=np.clip(np.rint((u-center)/obs['pixels_to_grid']+obs['origin_crop_x']).astype(int),0,w-1)
  yy=np.clip(np.rint((gz-ground)/obs['pixels_to_grid']+obs['ground_crop_y']).astype(int),0,h-1)
  rgba=dat[yy,xx].copy()
  # Search closest supported foreground, never blend white background.
  for radius in [1,2,3,4,6]:
   bad=np.where(rgba[:,3]<.5)[0]
   if not len(bad):break
   for dx,dy in [(-radius,0),(radius,0),(0,-radius),(0,radius)]:
    cand=dat[np.clip(yy[bad]+dy,0,h-1),np.clip(xx[bad]+dx,0,w-1)]
    keep=(rgba[bad,3]<.5)&(cand[:,3]>.5);rgba[bad[keep]]=cand[keep]
  weights.append(np.maximum(.03,norm)**2*(rgba[:,3]>.5));values.append(rgba[:,:3])
 ww=np.stack(weights,axis=1);col=np.stack(values,axis=1)
 valid=ww.sum(axis=1)>0
 rgb=np.full((len(coords),3),.045,dtype=np.float32);rgb[valid]=(col[valid]*ww[valid,:,None]).sum(axis=1)/ww[valid].sum(axis=1)[:,None]
 attr=mesh.data.color_attributes.get('COLOR_0')
 if attr is None:attr=mesh.data.color_attributes.new(name='COLOR_0',type='FLOAT_COLOR',domain='POINT')
 if attr.domain=='POINT':
  for i,c in enumerate(rgb):attr.data[i].color=(*map(float,c),1)
 else:
  for l in mesh.data.loops:attr.data[l.index].color=(*map(float,rgb[l.vertex_index]),1)
 for mat in mesh.data.materials:
  mat.use_nodes=True;nodes=mat.node_tree.nodes;bs=next(x for x in nodes if x.type=='BSDF_PRINCIPLED');v=nodes.new('ShaderNodeVertexColor');v.layer_name=attr.name;mat.node_tree.links.new(v.outputs['Color'],bs.inputs['Base Color'])
# Named hierarchy copied from earlier successful canonical rig. Pose coordinates are newly inferred.
model=json.loads(canonical.read_text())['models']['male']
parents={j['name']:None if j['parent']=='Armature' else j['parent'] for j in model['joints']}
assert len(parents)==65
p={'root':(0,0,0),'pelvis':(0,0,.87),'spine_01':(0,0,1.00),'spine_02':(0,0,1.14),'spine_03':(0,0,1.31),'neck_01':(0,0,1.48),'Head':(0,0,1.55)}
for side,sgn in [('l',1),('r',-1)]:
 def point(name,x,y,z):p[name+'_'+side]=(x*sgn,y,z)
 for name,x,y,z in [
 ('clavicle',.075,0,1.41),('upperarm',.21,0,1.41),('lowerarm',.36,0,1.20),('hand',.49,0,1.03),
 ('thigh',.10,0,.86),('calf',.105,0,.48),('foot',.11,0,.10),('ball',.11,-.095,.04),('ball_leaf',.11,-.16,.035)]:point(name,x,y,z)
 for k,name in enumerate(['thumb','index','middle','ring','pinky']):
  for j in range(1,5):
   key=f'{name}_{j:02d}'+('_leaf' if j==4 else '')
   point(key,.495+.017*j-(.006 if name=='thumb' else 0),-.025+.016*k,1.04-.019*j)
for name,parent,xyz in [('jaw','Head',(0,-.035,1.57)),('eye_l','Head',(.032,-.075,1.65)),('eye_r','Head',(-.032,-.075,1.65))]:
 parents[name]=parent;p[name]=xyz
assert set(p)==set(parents),(set(parents)-set(p),set(p)-set(parents))
arm=bpy.data.armatures.new('SR_AnatomicalRig');rig=bpy.data.objects.new('SR_AnatomicalRig',arm);bpy.context.collection.objects.link(rig)
bpy.ops.object.select_all(action='DESELECT');rig.select_set(True);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
children={k:[n for n,v in parents.items() if v==k] for k in p}
tails={}
for name,xyz in p.items():
 b=arm.edit_bones.new(name);b.head=Vector(xyz)
 # Root not a deform segment; jaw/eyes tiny helpers, head aimed up.
 if name=='root':tail=Vector((0,0,.2))
 elif name=='Head':tail=Vector((0,0,1.75))
 elif children[name]:tail=Vector(p[children[name][0]])
 else:tail=Vector(xyz)+Vector((0,0,.015))
 if (tail-b.head).length<1e-5:tail=b.head+Vector((0,0,.025))
 b.tail=tail;tails[name]=tuple(tail)
 b.use_deform=name!='root'
for name,parent in parents.items():
 if parent:arm.edit_bones[name].parent=arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
# Mesh vertices retain color attribute and original continuous surface.
import numpy as np
xyz=np.array([tuple(v.co) for v in mesh.data.vertices],dtype=np.float32)
deform=[name for name in p if name not in ('root','jaw','eye_l','eye_r') and '_leaf' not in name]
dists=[]
for k in deform:
 a=np.array(p[k]);b=np.array(tails[k]);v=b-a
 proj=np.clip(((xyz-a)*v).sum(axis=1)/(v*v).sum(),0,1)
 dist=np.linalg.norm(xyz-a-proj[:,None]*v,axis=1)
 # Head area belongs to head, not neck/clavicle; cape remains a blended rough envelope.
 if k=='Head':dist=np.where(xyz[:,2]>1.54,dist*.5,dist+.2)
 if 'index_' in k or 'ring_' in k or 'middle_' in k or 'thumb_' in k or 'pinky_' in k:dist=np.where(np.abs(xyz[:,0])>.46,dist,dist+.35)
 dists.append(dist)
ds=np.stack(dists,axis=1);indices=np.argsort(ds,axis=1)[:,:4]
groups={name:mesh.vertex_groups.new(name=name) for name in deform}
for i,cols in enumerate(indices):
 dist=ds[i,cols];weights=1/(dist+.012)**3;weights/=weights.sum()
 for col,w in zip(cols,weights):
  if w>1e-6:groups[deform[col]].add([i],float(w),'REPLACE')
mesh.parent=rig;mod=mesh.modifiers.new('Skin','ARMATURE');mod.object=rig
# Preserve helper bones in exported skin via armature, not fabricated face motion.
for name in ('jaw','eye_l','eye_r'):mesh.vertex_groups.new(name=name)
rig.animation_data_create()
scene=bpy.context.scene;scene.render.fps=30
def clip(name,duration,tracks):
 for bone in rig.pose.bones:bone.rotation_mode='XYZ';bone.rotation_euler=(0,0,0)
 for b,keys in tracks.items():
  pb=rig.pose.bones[b]
  for frame,angles in keys:
   pb.rotation_euler=[math.radians(a) for a in angles];pb.keyframe_insert('rotation_euler',frame=frame)
 act=rig.animation_data.action;act.name=name
 track=rig.animation_data.nla_tracks.new();track.name=name;track.strips.new(name,1,act);rig.animation_data.action=None
clip('stand_motion',30,{'spine_02':[(1,(0,0,0)),(16,(2,0,0)),(31,(0,0,0))]})
clip('strike_motion',30,{'upperarm_r':[(1,(0,0,0)),(10,(0,0,-55)),(18,(0,0,32)),(31,(0,0,0))],'lowerarm_r':[(1,(0,0,0)),(10,(40,0,0)),(18,(8,0,0)),(31,(0,0,0))]})
clip('walk_motion',30,{'thigh_l':[(1,(22,0,0)),(16,(-22,0,0)),(31,(22,0,0))],'thigh_r':[(1,(-22,0,0)),(16,(22,0,0)),(31,(-22,0,0))],'calf_l':[(1,(0,0,0)),(16,(35,0,0)),(31,(0,0,0))],'calf_r':[(1,(35,0,0)),(16,(0,0,0)),(31,(35,0,0))]})
for b in rig.pose.bones:b.rotation_euler=(0,0,0)
scene.frame_set(1)
path=out/'candidate.glb';props={x.identifier for x in bpy.ops.export_scene.gltf.get_rna_type().properties}
opts=dict(filepath=str(path),export_format='GLB',export_animations=True)
if 'export_animation_mode' in props:opts['export_animation_mode']='NLA_TRACKS'
bpy.ops.export_scene.gltf(**opts)
raw=path.read_bytes();n,typ=struct.unpack('<I4s',raw[12:20]);g=json.loads(raw[20:20+n]);assert typ==b'JSON'
skins=g.get('skins',[]);assert skins and len(skins[0]['joints'])>=65
animations=[a['name'] for a in g.get('animations',[])];assert set(['stand_motion','walk_motion','strike_motion']).issubset(animations),animations
assert all(abs(sum(x.weight for x in v.groups)-1)<.002 for v in mesh.data.vertices)
meta={'assetId':'PERSON_RIGGED_HULL_001','sourceMode':'four_view_visual_hull_inferred_joint_weights','reviewRequired':True,'approvalRequired':True,'publicationAllowed':False,'boneCount':len(skins[0]['joints']),'canonicalBones':65,'faceHelperBones':3,'colorMethod':'normal-weighted source foreground projection' if analysis else 'original vertex color','vertexCount':len(mesh.data.vertices),'animations':animations,'glbSha256':hashlib.sha256(raw).hexdigest(),'limitations':['inferred skeleton positions','shell includes occluded cloak','not anatomical skinning or facial expressions','no IK or ragdoll'],'joints':[{'id':k,'parentId':parents[k],'headM':p[k],'tailM':tails[k]} for k in p]}
(out/'candidate.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print('VERIFIED RIG',len(skins[0]['joints']),len(mesh.data.vertices),animations)
