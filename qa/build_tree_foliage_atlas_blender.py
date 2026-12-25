#!/usr/bin/env python3
"""Cycles-generated 2x2 foliage atlas, using original 3D leaf meshes.

Evidence-only mid/far LOD input. Never modifies near GLB, registry or approvals.
All geometry/textures are procedurally created in Blender; no paid dependencies.
"""
import argparse, math, random, sys
from pathlib import Path
import bpy
from mathutils import Vector

parser=argparse.ArgumentParser()
parser.add_argument("--output",required=True)
parser.add_argument("--species",choices=("broadleaf","conifer"),required=True)
args=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
out=Path(args.output);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
rng=random.Random(9204 if args.species=="broadleaf" else 9205)
materials=[]
for i,c in enumerate(((.065,.20,.035),(.11,.27,.055),(.15,.32,.07))):
 m=bpy.data.materials.new("PROCEDURAL_NOT_PHOTO_PBR_%d"%i)
 m.diffuse_color=(*c,1);m.use_nodes=True
 m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value=(*c,1)
 m.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value=.8
 materials.append(m)
def blade(center,axis,side,length,width,idx):
 f=axis.normalized();s=side.normalized()
 verts=[center,center+f*length*.42+s*width,
        center+f*length*.52+Vector((0,0,length*.10)),
        center+f*length*.42-s*width,center+f*length]
 mesh=bpy.data.meshes.new("leaf")
 mesh.from_pydata([tuple(v) for v in verts],[],[(0,1,2),(0,2,3),(1,4,2),(2,4,3)])
 mesh.materials.append(materials[idx%3])
 obj=bpy.data.objects.new("3D_leaf",mesh);bpy.context.collection.objects.link(obj)
def cluster(seed):
 rng.seed(9204+seed if args.species=="broadleaf" else 9205+seed)
 count=96 if args.species=="broadleaf" else 192
 for i in range(count):
  theta=i*2.399963229728653+rng.uniform(-.25,.25)
  radius=rng.uniform(.06,.70)
  z=rng.uniform(-.30,.30)
  center=Vector((math.cos(theta)*radius,math.sin(theta)*radius*.65,z))
  axis=Vector((math.cos(theta+rng.uniform(-1,1)),math.sin(theta+rng.uniform(-1,1)),rng.uniform(-.35,.75))).normalized()
  side=Vector((-axis.y,axis.x,.16))
  if args.species=="conifer":length,width=rng.uniform(.22,.38),rng.uniform(.016,.030)
  else:length,width=rng.uniform(.30,.55),rng.uniform(.09,.17)
  blade(center,axis,side,length,width,i)
world=bpy.context.scene.world
if world is None:world=bpy.data.worlds.new("AtlasWorld");bpy.context.scene.world=world
world.use_nodes=True
world.node_tree.nodes["Background"].inputs["Color"].default_value=(.45,.48,.50,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=.8
bpy.ops.object.light_add(type="AREA",location=(2,-3,5))
light=bpy.context.object;light.data.energy=650;light.data.size=4
bpy.ops.object.camera_add(location=(0,-4.5,1.4))
cam=bpy.context.object;cam.rotation_euler=(Vector((0,0,0))-cam.location).to_track_quat("-Z","Y").to_euler()
cam.data.type="ORTHO";cam.data.ortho_scale=2.35
scene=bpy.context.scene;scene.camera=cam
scene.render.engine="CYCLES";scene.cycles.samples=16
scene.render.film_transparent=True
scene.render.resolution_x=256;scene.render.resolution_y=256
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.image_settings.color_mode="RGBA"
tiles=[]
for i in range(4):
 for obj in list(bpy.data.objects):
  if obj.type=="MESH":bpy.data.objects.remove(obj,do_unlink=True)
 cluster(i)
 tile=out/("cluster_%d.png"%i)
 scene.render.filepath=str(tile)
 bpy.ops.render.render(write_still=True)
 tiles.append(bpy.data.images.load(str(tile),check_existing=False))
# Blender images expose bottom-up RGBA float pixels; assemble without Pillow.
atlas=bpy.data.images.new("foliage_atlas_unapproved",width=512,height=512,alpha=True)
pixels=[0.0]*(512*512*4)
for index,img in enumerate(tiles):
 src=list(img.pixels)
 ox=(index%2)*256;oy=(1-index//2)*256
 for y in range(256):
  start=((oy+y)*512+ox)*4
  pixels[start:start+1024]=src[y*1024:(y+1)*1024]
atlas.pixels[:]=pixels
atlas.filepath_raw=str(out/(args.species+"-foliage-atlas-unapproved.png"))
atlas.file_format="PNG";atlas.save()
import json
(out/(args.species+"-foliage-atlas-unapproved.json")).write_text(json.dumps({
 "species":args.species,"atlasSize":[512,512],"tileSize":[256,256],
 "tiles":4,"source":"procedural 3D mesh leaf clusters rendered with Blender Cycles",
 "usage":"mid/far LOD candidate only","near3DLeavesPreserved":True,
 "photoPBRVerified":False,"approved":False,"lodPromoted":False,
 "requiresVisualReview":True,"requiresMobileReview":True
},indent=2))
# Export a separate, UNAPPROVED mid/far GLB with 3 crossed planes per cluster.
# UVs point into the 2x2 atlas. This never replaces the near 3D leaf GLB.
for obj in list(bpy.data.objects):
 if obj.type=="MESH":bpy.data.objects.remove(obj,do_unlink=True)
tex=bpy.data.images.load(str(out/(args.species+"-foliage-atlas-unapproved.png")),check_existing=False)
mat=bpy.data.materials.new("UNAPPROVED_ATLAS_ALPHA")
mat.use_nodes=True
bsdf=mat.node_tree.nodes.get("Principled BSDF")
image_node=mat.node_tree.nodes.new("ShaderNodeTexImage");image_node.image=tex
mat.node_tree.links.new(image_node.outputs["Color"],bsdf.inputs["Base Color"])
mat.node_tree.links.new(image_node.outputs["Alpha"],bsdf.inputs["Alpha"])
mat.surface_render_method="DITHERED"
mat.use_backface_culling=False
verts=[];faces=[];uvs=[]
for tile in range(4):
 # Four independently rotatable clusters arranged as a sample foliage crown.
 cx=(-.75 if tile%2==0 else .75);cy=(-.55 if tile//2==0 else .55)
 for direction in range(3):
  angle=direction*math.pi/3+tile*.21
  dx=math.cos(angle)*.68;dy=math.sin(angle)*.68
  base=len(verts)
  verts.extend([(cx-dx,cy-dy,-.65),(cx+dx,cy+dy,-.65),
                (cx+dx,cy+dy,.65),(cx-dx,cy-dy,.65)])
  faces.append((base,base+1,base+2,base+3))
  u0=(tile%2)*.5;u1=u0+.5
  v0=(1-tile//2)*.5;v1=v0+.5
  uvs.append(((u0,v0),(u1,v0),(u1,v1),(u0,v1)))
mesh=bpy.data.meshes.new("MID_FAR_ONLY_CROSSED_PLANES")
mesh.from_pydata(verts,[],faces);mesh.materials.append(mat)
uv_layer=mesh.uv_layers.new(name="FoliageAtlasUV")
for polygon,coords in zip(mesh.polygons,uvs):
 for loop_index,uv in zip(polygon.loop_indices,coords):
  uv_layer.data[loop_index].uv=uv
obj=bpy.data.objects.new("UNAPPROVED_MID_FAR_FOLIAGE",mesh)
bpy.context.collection.objects.link(obj)
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True);bpy.context.view_layer.objects.active=obj
bpy.ops.export_scene.gltf(filepath=str(out/(args.species+"-midfar-unapproved.glb")),
 export_format="GLB",use_selection=True,export_materials="EXPORT")
import struct
glb=(out/(args.species+"-midfar-unapproved.glb")).read_bytes()
assert struct.unpack_from("<4sII",glb)==(b"glTF",2,len(glb))
assert len(glb)>2000
print("TREE_FOLIAGE_ATLAS_UNAPPROVED",args.species,4,"MIDFAR_GLB",len(glb))
