import argparse, hashlib, json, math, struct, sys
from pathlib import Path
import bpy
from mathutils import Vector
p=argparse.ArgumentParser();p.add_argument('--source',type=Path,required=True);p.add_argument('--sha',required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
raw=a.source.read_bytes(); assert hashlib.sha256(raw).hexdigest()==a.sha
n,typ=struct.unpack_from('<II',raw,12); assert typ==0x4e4f534a
d=json.loads(raw[20:20+n]); offset=28+n
mesh=next(m for m in d['meshes'] if m.get('name')=='PhotogrammetricRelief'); attrs=mesh['primitives'][0]['attributes']
def accessor(key,width):
 acc=d['accessors'][attrs[key]]; view=d['bufferViews'][acc['bufferView']]
 assert acc['componentType']==5126 and not acc.get('sparse')
 start=offset+view.get('byteOffset',0)+acc.get('byteOffset',0)
 return [struct.unpack_from('<'+'f'*width,raw,start+i*view.get('byteStride',width*4)) for i in range(acc['count'])]
grid={}
for (x,h,z),(u,v) in zip(accessor('POSITION',3),accessor('TEXCOORD_0',2)):
 assert abs(u-(x+2)/2)<1e-4 and abs(v-z/2)<1e-4
 ix,iz=round((x+2)*24),round((z+2)*24)
 assert (ix,iz) not in grid or abs(grid[ix,iz]-h)<1e-6
 grid[ix,iz]=h
assert len(grid)==97**2
assert max(abs(grid[x,z]) for z in range(97) for x in range(97) if x in (0,96) or z in (0,96))<1e-5
def coarse_height(u,v):
 x=min(31,int(u*32)); z=min(31,int(v*32)); U=u*32-x; V=v*32-z
 A,B,D,E=grid[x*3,z*3],grid[x*3+3,z*3],grid[x*3,z*3+3],grid[x*3+3,z*3+3]
 return A*(1-V)+D*(V-U)+E*U if U<=V else A*(1-U)+E*V+B*(U-V)
def surface(x,z,s,weight):
 u,v=x/s,z/s
 c=coarse_height(u,v)
 if s==32:return c
 edge=min(u,v,1-u,1-v)*4
 t=max(0,min(1,edge/.25)); fade=t*t*(3-2*t)*weight
 return c+(grid[x,z]-c)*fade
assert all(abs(surface(x,z,96,1)-coarse_height(x/96,z/96))<1e-8 for z in range(97) for x in range(97) if x in (0,96) or z in (0,96))
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(a.source))
src=next(o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('PhotogrammetricRelief'))
material=src.data.materials[0]
for o in list(bpy.data.objects):bpy.data.objects.remove(o,do_unlink=True)
for xoff,yoff,s,w in [(0,0,96,1),(4,0,96,.5),(0,4,32,0),(4,4,32,0)]:
 coords=[(xoff+4*x/s-2,yoff+4*z/s-2,surface(x,z,s,w)) for z in range(s+1) for x in range(s+1)]
 faces=[]
 for z in range(s):
  for x in range(s):
   i=z*(s+1)+x;faces.extend([(i,i+1,i+s+2),(i,i+s+2,i+s+1)])
 me=bpy.data.meshes.new('Research');me.from_pydata(coords,[],faces);me.update()
 ob=bpy.data.objects.new('Research',me);bpy.context.collection.objects.link(ob);me.materials.append(material);uv=me.uv_layers.new()
 normals=[]
 for z in range(s+1):
  for x in range(s+1):
   gx=gz=0
   if x not in (0,s) and z not in (0,s):
    gx=(coords[z*(s+1)+x+1][2]-coords[z*(s+1)+x-1][2])/(8/s)
    gz=(coords[(z+1)*(s+1)+x][2]-coords[(z-1)*(s+1)+x][2])/(8/s)
   normals.append(Vector((-gx,-gz,1)).normalized())
 for poly in me.polygons:
  poly.use_smooth=True
  for li in poly.loop_indices:
   v=me.vertices[me.loops[li].vertex_index].co;uv.data[li].uv=((v.x+2)/2,1-(v.y+2)/2)
 me.normals_split_custom_set_from_vertices(normals)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=16;scene.cycles.use_denoising=False
scene.render.resolution_x=640;scene.render.resolution_y=480;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('ReviewWorld');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.32,.36,.42,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.65
bpy.ops.object.light_add(type='AREA',location=(0,-4,7));bpy.context.object.data.energy=1800;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=5;bpy.context.object.rotation_euler=(Vector((2,2,0))-bpy.context.object.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam;cam.data.type='ORTHO'
a.output.mkdir(parents=True,exist_ok=True)
for name,loc,target,scale in [('seam-close',(5,-4,2.3),(2,2,0),5.2),('overview',(9,-8,11),(2,2,0),12)]:
 cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.data.ortho_scale=scale;scene.render.filepath=str(a.output/(name+'.png'));bpy.ops.render.render(write_still=True)
(a.output/'report.json').write_text(json.dumps({'sourceSha256':a.sha,'researchOnly':True,'approved':False,'triangles':40960,'nearGrid':96,'farGrid':32,'edgeFadeM':.25,'edgeHeightDifference':0,'mobileDeviceTested':False},indent=2))
