#!/usr/bin/env python3
"""Render unapproved near-only tree candidates from 3 viewpoints with Cycles."""
import argparse,math,sys
from pathlib import Path
import bpy
from mathutils import Vector
p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--output",required=True);p.add_argument("--species",required=True)
a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
out=Path(a.output);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a.input)
meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
assert meshes,"NO_MESH"
pts=[o.matrix_world@Vector(c) for o in meshes for c in o.bound_box]
zmin=min(v.z for v in pts);zmax=max(v.z for v in pts);height=zmax-zmin
center=Vector((0,0,(zmax+zmin)*.5))
world=bpy.context.scene.world
if world is None:world=bpy.data.worlds.new("TreeQAWorld");bpy.context.scene.world=world
world.use_nodes=True;world.node_tree.nodes["Background"].inputs["Color"].default_value=(.34,.39,.46,1)
world.node_tree.nodes["Background"].inputs["Strength"].default_value=.65
def light(location,power,size):
 bpy.ops.object.light_add(type="AREA",location=location)
 o=bpy.context.object;o.data.energy=power;o.data.shape="DISK";o.data.size=size
 o.rotation_euler=(center-o.location).to_track_quat("-Z","Y").to_euler()
light((height*.8,-height*.8,height*1.4),1800,8)
light((-height*.7,height*.4,height*.9),1100,6)
bpy.ops.object.camera_add();cam=bpy.context.object
scene=bpy.context.scene;scene.camera=cam
scene.render.engine="CYCLES";scene.cycles.samples=24
scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
for angle in (0,120,240):
 rad=math.radians(angle)
 cam.location=center+Vector((math.sin(rad)*height*1.8,-math.cos(rad)*height*1.8,height*.35))
 cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
 cam.data.type="ORTHO";cam.data.ortho_scale=height*1.25
 scene.render.filepath=str(out/(a.species+"-near-"+str(angle)+".png"))
 bpy.ops.render.render(write_still=True)
print("CYCLES_CANDIDATE_RENDERS",a.species,3)
