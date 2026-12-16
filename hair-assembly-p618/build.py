"""Blender P618: retain P615 clumps, add rear material and mount on measured Altea P597 skin."""
import bpy, sys, json, math, hashlib, shutil
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils import Quaternion
args=sys.argv[sys.argv.index('--')+1:]
raw,parts,out=map(lambda p:Path(p).resolve(),args[:3]);out.mkdir(parents=True,exist_ok=True)
head_path=Path(args[3]).resolve() if len(args)>3 else None
cap_path=Path(args[4]).resolve() if len(args)>4 else None
def clear():
 bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def import_glb(p):
 old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(p))
 return [o for o in bpy.data.objects if o not in old]
def export(obs,p):
 bpy.ops.object.select_all(action='DESELECT')
 for o in obs:o.select_set(True)
 bpy.context.view_layer.objects.active=obs[0]
 bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,export_animations=False)
 assert p.stat().st_size>1000
def srgb(a):return a/12.92 if a<=.04045 else ((a+.055)/1.055)**2.4
def material(name,color,im=None):
 m=bpy.data.materials.new(name);m.diffuse_color=tuple(color)+(1,);m.use_nodes=True
 bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=.54
 if im:
  t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=im;m.node_tree.links.new(t.outputs['Color'],bs.inputs['Base Color'])
 return m
def strand_image(name,col):
 # Inferred, not a second photographed texture. Circumferential fine streaks
 # run along the lock's longitudinal UV; exact color from original source.
 W,H=256,128
 im=bpy.data.images.new(name,width=W,height=H,alpha=False)
 pix=[]
 for v in range(H):
  for u in range(W):
   x=u/W;y=v/H
   q=1+.115*math.sin(2*math.pi*(17*x+.065*math.sin(6*y)))+.057*math.sin(2*math.pi*(47*x+.11*y))+.026*math.cos(2*math.pi*(97*x+.17*y))
   pix.extend([min(1,max(0,c*q)) for c in col]+[1])
 im.pixels.foreach_set(pix);im.pack();return im
def mats(pack):
 col=[srgb(c/255) for c in pack['color']]
 im=bpy.data.images.load(str(raw/(pack['source']+'.png')),check_existing=True);im.pack()
 return [material(pack['id']+' observed projection',col,im),material(pack['id']+' inferred rear directional fibers',col,strand_image(pack['id']+' inferred rear',col))]
def create(pack,materials,prefix,transform,reverse=False):
 result=[]
 for g in pack['groups']:
  lo,hi=g['first'],g['last'];K=g['sides'];N=g['rings']
  coords=[tuple(pack['positions'][3*i:3*i+3]) for i in range(lo,hi+1)]
  inds=pack['indices'][g['start']:g['start']+g['count']]
  faces=[tuple(i-lo for i in inds[j:j+3]) for j in range(0,len(inds),3)]
  if reverse:faces=[q[::-1] for q in faces]
  mesh=bpy.data.meshes.new(prefix+'_'+g['id']);mesh.from_pydata([transform(*p) for p in coords],[],faces);mesh.update()
  o=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(o)
  for m in materials:mesh.materials.append(m)
  uv=mesh.uv_layers.new(name='UVMap')
  for f in mesh.polygons:
   f.use_smooth=True
   rear=sum(pack['projected'][lo+i] for i in f.vertices)/len(f.vertices)<.5
   f.material_index=int(rear)
   ringids=[i%K for i in f.vertices if i<N*K];seam=0 in ringids and K-1 in ringids
   for li in f.loop_indices:
    i=mesh.loops[li].vertex_index;x,y,z=coords[i]
    if rear:
     u=i%K/K if i<N*K else .5
     if seam and u==0:u=1
     v=(i//K)/max(1,N-1) if i<N*K else float(i==N*K+1)
     uv.data[li].uv=(u,v)
    else:uv.data[li].uv=((x+1)/2,(y+1)/2)
  o['p615_part']=pack['id'];o['source_sha256']=pack['sourceSHA'];o['back_is_inferred']=True;result.append(o)
 return result
def local(x,y,z):return (x,-z,y)
packs={k:json.loads((parts/(k+'.json')).read_text()) for k in ('fringe','braid','bun')}
clear();materials={k:mats(v) for k,v in packs.items()}
for k,p in packs.items():
 obs=create(p,materials[k],k,local);export(obs,out/(k+'.glb'))
 for o in obs:bpy.data.objects.remove(o,do_unlink=True)
shutil.copyfile(parts/'parts-audit.json',out/'parts-audit.json')
if head_path is None:
 print('P618 standalone parts generated; no head fitted');sys.exit(0)
assert head_path.is_file() and cap_path and cap_path.is_file()
head=import_glb(head_path)
skin=[o for o in head if o.type=='MESH' and 'skin' in o.name.lower()]
ears=[o for o in head if o.type=='MESH' and 'ear_' in o.name.lower()]
assert skin and len(ears)==2,(str(head_path),[o.name for o in head])
assert not any('hair_' in o.name.lower() for o in head if o.type=='MESH')
def points(obs):return [o.matrix_world@v.co for o in obs for v in o.data.vertices]
def tree(obs):
 vs=[];fs=[]
 for o in obs:
  if o.type!='MESH':continue
  start=len(vs);vs.extend(o.matrix_world@v.co for v in o.data.vertices)
  fs.extend(tuple(start+i for i in f.vertices) for f in o.data.polygons)
 return BVHTree.FromPolygons(vs,fs)
P=points(skin);lo=Vector(tuple(min(v[i] for v in P) for i in range(3)));hi=Vector(tuple(max(v[i] for v in P) for i in range(3)))
H=hi.z-lo.z;W=hi.x-lo.x;D=hi.y-lo.y;cx=(lo.x+hi.x)/2;cy=(lo.y+hi.y)/2
assert H>1e-5 and .2<W/H<1.8 and .2<D/H<1.8
E=points(ears);et=max(v.z for v in E);eb=min(v.z for v in E)
skull=tree(skin);scalp_tree=None;obstacle=tree([o for o in head if o.type=='MESH']);misses=0
def cast(x,z,back=False):
 global misses
 direction=1 if back else -1
 p,n,_,_=skull.ray_cast(Vector((x,cy+direction*2*H,z)),Vector((0,-direction,0)),4*H)
 if p is None and scalp_tree is not None:p,_,_,_=scalp_tree.ray_cast(Vector((x,cy+direction*2*H,z)),Vector((0,-direction,0)),4*H)
 if p is None:misses+=1
 return p
def radial(a,z):
 global misses
 d=Vector((math.sin(a),-math.cos(a),0));p,n,_,_=skull.ray_cast(Vector((cx,cy,z))+2*H*d,-d,4*H)
 if p is None and scalp_tree is not None:p,_,_,_=scalp_tree.ray_cast(Vector((cx,cy,z))+2*H*d,-d,4*H)
 if p is None:
  misses+=1
  p,_,_,_=skull.find_nearest(Vector((cx,cy,z))+d*max(W,D)*.46)
 return p,d
def bounds(k):
 p=packs[k]['positions'];return [(min(p[i::3]),max(p[i::3])) for i in range(3)]
def normalize(q,b):return (q-b[0])/max(1e-9,b[1]-b[0])
# Actual cap from the same P606/P597 head, no generic ellipsoid and no head geometry edit.
cap=import_glb(cap_path);cap=[o for o in cap if o.type=='MESH'];assert cap
scalp_tree=tree(cap)
for o in cap:
 o.name='altea_scalp_base';o.data.materials.clear();o.data.materials.append(material('scalp underlayer',tuple(srgb(c/255)*.7 for c in packs['fringe']['color'])))
hair={'scalp':cap}
f=bounds('fringe')
# Crown and ear anchors, separate from longest tendrils; sample real forward skin
# at each vertex; outer locks retain the front image silhouette.
# Fit a smooth front envelope from the measured skin and cap, avoiding
# discontinuous per-vertex ray jumps along holes, eyelashes and facial seams.
from mathutils.kdtree import KDTree
front_samples=[v for v in P+points(cap) if v.y<cy and v.z>=eb-.02*H]
kd=KDTree(len(front_samples))
for i,v in enumerate(front_samples):kd.insert(Vector((v.x,0,v.z)),i)
kd.balance()
NX,NZ=25,25
grid=[]
for j in range(NZ):
 row=[]
 for i in range(NX):
  X=cx+(i/(NX-1)-.5)*W*1.12;Z=eb+j/(NZ-1)*(hi.z-eb)
  near=kd.find_n(Vector((X,0,Z)),32)
  vals=sorted(front_samples[k].y for _,k,_ in near)
  row.append(sum(vals[:8])/8)
 grid.append(row)
for _ in range(3):
 grid=[[sum(grid[max(0,min(NZ-1,j+dj))][max(0,min(NX-1,i+di))] for di in (-1,0,1) for dj in (-1,0,1))/9 for i in range(NX)] for j in range(NZ)]
def envelope(u,Z):
 v=max(0,min(1,(Z-eb)/(hi.z-eb)));i=min(NX-2,int(u*(NX-1)));j=min(NZ-2,int(v*(NZ-1)));a=u*(NX-1)-i;b=v*(NZ-1)-j
 return (1-b)*((1-a)*grid[j][i]+a*grid[j][i+1])+b*((1-a)*grid[j+1][i]+a*grid[j+1][i+1])
def fringe(x,y,z):
 u=normalize(x,f[0]);v=normalize(y,f[1]);w=normalize(z,f[2])
 X=cx+(u-.5)*W*1.12
 Z=eb-.40*H+v*(hi.z-eb+.43*H)+H*.13*(1-abs(2*u-1))*(1-v)
 Y=envelope(u,Z)-H*(.042+.11*w)
 return (X,Y,Z)
hair['fringe']=create(packs['fringe'],materials['fringe'],'fringe',fringe)
b=bounds('bun');root_z=eb+.38*(et-eb)
# Back knot is a separate volume sitting behind the actual nape/back skull.
posterior=[v for v in points(cap) if v.y>cy and abs(v.x-cx)<.22*W and abs(v.z-root_z)<.12*H]
assert len(posterior)>15,'no measured rear cap attachment'
back_y=sorted(v.y for v in posterior)[int(.90*len(posterior))]
def bun(x,y,z):
 u=normalize(x,b[0]);v=normalize(y,b[1]);w=normalize(z,b[2])
 return (cx-(u-.5)*W*.84,back_y+H*(-.024+.25*w),root_z+(v-.5)*H*.52)
hair['bun']=create(packs['bun'],materials['bun'],'bun',bun)
# Diagonal source braid mapped onto each measured side from near crown to knot.
# Its three interwoven strand meshes and cross sections remain separate.
bp=packs['braid']['positions'];xy=[(bp[i],bp[i+1]) for i in range(0,len(bp),3)]
mx=sum(a for a,b in xy)/len(xy);my=sum(b for a,b in xy)/len(xy)
sxx=sum((a-mx)**2 for a,b in xy);syy=sum((b-my)**2 for a,b in xy);sxy=sum((a-mx)*(b-my) for a,b in xy)
theta=.5*math.atan2(2*sxy,sxx-syy);T=(math.cos(theta),math.sin(theta));U=(-T[1],T[0])
if T[1]<0:T=(-T[0],-T[1]);U=(-U[0],-U[1])
ts=[(a-mx)*T[0]+(b-my)*T[1] for a,b in xy];us=[(a-mx)*U[0]+(b-my)*U[1] for a,b in xy]
tb,ub=(min(ts),max(ts)),(min(us),max(us));bb=bounds('braid')
for side in (-1,1):
 def braid(x,y,z,side=side):
  t=normalize((x-mx)*T[0]+(y-my)*T[1],tb);u=normalize((x-mx)*U[0]+(y-my)*U[1],ub)-.5;w=normalize(z,bb[2])
  a=side*(.58+2.39*t);Z=hi.z-H*(.13+.43*t)+u*.105*H
  p,d=radial(a,Z)
  if p is None:raise RuntimeError('missing measured braid attachment')
  p=p+d*H*(.018+.065*w);return (p.x,p.y,p.z)
 hair['braid-left' if side<0 else 'braid-right']=create(packs['braid'],materials['braid'],'braid-L' if side<0 else 'braid-R',braid,reverse=side<0)
hair_objs=[o for obs in hair.values() for o in obs]
# Per-part signed nearest-surface sample; separate intended scalp cap contact.
collision={}
for k,obs in hair.items():
 if k=='scalp':continue
 n=inside=0
 for o in obs:
  for i in range(0,len(o.data.vertices),max(1,len(o.data.vertices)//160)):
   v=o.data.vertices[i]
   p=o.matrix_world@v.co;hit,no,_,dist=obstacle.find_nearest(p)
   if hit is not None:
    n+=1;inside+=int((p-hit).dot(no)<-H*.008)
 collision[k]={'samples':n,'insideEstimate':inside,'continuousCollisionVerified':False}
export(hair_objs,out/'altea-hair.glb')
# Original head file copied byte-for-byte. Client loads both at matching axes.
shutil.copyfile(head_path,out/'altea-skinhead.glb')
audit={'stage':'P618 tentative assembly','sourceHeadSHA256':hashlib.sha256(head_path.read_bytes()).hexdigest(),'sourceCapSHA256':hashlib.sha256(cap_path.read_bytes()).hexdigest(),'headMeshes':[o.name for o in skin],'earMeshes':[o.name for o in ears],'skinBounds':[list(lo),list(hi)],'earZ':[eb,et],'coordinateSystem':'Blender X right Y back Z up; glTF X right Y up Z front','parts':{k:[o.name for o in obs] for k,obs in hair.items()},'sampledCollision':collision,'rayMisses':misses,'visualApproved':False,'hiddenViewsMeasured':False,'gates':{'G0':'actual Altea head sampled; crown/ears/back bounds','G1':'candidate; five views require signoff','G2':'front source projection plus inferred longitudinal rear texture','G3':'sampled collision, not continuous proof','G4':'GLB export, reimport pending','G5':'unapproved'}}
(out/'assembly-audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False))
# Geometry review renders; unchanged head + assembly in five directions.
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_cavity=True;sc.display.shading.background_type='WORLD'
sc.render.resolution_x=640;sc.render.resolution_y=640;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
camd=bpy.data.cameras.new('review');cam=bpy.data.objects.new('review',camd);sc.collection.objects.link(cam);sc.camera=cam;camd.type='ORTHO';camd.ortho_scale=H*1.5
target=Vector((cx,cy,hi.z-.51*H))
for name,d in [('front',(0,-1,0)),('left',(-1,0,0)),('right',(1,0,0)),('rear',(0,1,0)),('crown',(0,0,1))]:
 cam.location=target+Vector(d)*H*4;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'altea-assembly.blend'))
# Round trip: the runtime GLB must actually carry each independent part and texture.
reloaded=import_glb(out/'altea-hair.glb')
meshes=[o for o in reloaded if o.type=='MESH'];assert len(meshes)>=len(hair_objs)
assert all(all(math.isfinite(c) for v in o.data.vertices for c in v.co) for o in meshes)
audit['gates']['G4']='GLB and Blender reimport passed; phone performance untested';(out/'assembly-audit.json').write_text(json.dumps(audit,indent=2,ensure_ascii=False))
print('P618_ASSEMBLY',json.dumps(audit,ensure_ascii=False),flush=True)
