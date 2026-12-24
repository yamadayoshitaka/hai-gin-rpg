#!/usr/bin/env python3
"""Blender background render for review-only field candidates; never publishes assets."""
import argparse
import json
import math
from pathlib import Path
import bpy

parser=argparse.ArgumentParser()
parser.add_argument("--root",required=True)
parser.add_argument("--output",required=True)
args=parser.parse_args(__import__("sys").argv[__import__("sys").argv.index("--")+1:])
root=Path(args.root)
out=Path(args.output)
out.mkdir(parents=True,exist_ok=True)
manifest=json.loads((root/"manifest.json").read_text())
assert manifest["registryMutation"] is False
assert manifest["qualityGates"]["publishEligible"] is False
# Cycles CPU is a reference-quality review renderer, not the Android runtime renderer.
bpy.context.scene.render.engine="CYCLES"
bpy.context.scene.cycles.device="CPU"
bpy.context.scene.cycles.samples=32
bpy.context.scene.cycles.use_denoising=True
scene=bpy.context.scene
scene.render.threads_mode="FIXED"
scene.render.threads=2
scene.render.resolution_x=640
scene.render.resolution_y=640
scene.render.resolution_percentage=100
scene.render.image_settings.file_format="PNG"
scene.render.film_transparent=False
scene.world.color=(.14,.16,.19)
results=[]
for name,variants in manifest["lods"].items():
 for lod in ("near","mid","far"):
  bpy.ops.object.select_all(action="SELECT")
  bpy.ops.object.delete(use_global=False)
  file=root/variants[lod]["glb"]
  bpy.ops.import_scene.gltf(filepath=str(file))
  models=[o for o in scene.objects if o.type=="MESH"]
  if not models:
   raise RuntimeError("missing mesh "+str(file))
  from mathutils import Vector
  points=[o.matrix_world @ Vector(corner) for o in models for corner in o.bound_box]
  low=Vector(tuple(min(p[i] for p in points) for i in range(3)))
  high=Vector(tuple(max(p[i] for p in points) for i in range(3)))
  center=(low+high)/2
  size=max((high-low).length,1)
  bpy.ops.object.camera_add(location=center+Vector((size*1.15,-size*1.55,size*.9)))
  camera=bpy.context.object
  direction=center-camera.location
  camera.rotation_euler=direction.to_track_quat("-Z","Y").to_euler()
  camera.data.type="ORTHO"
  camera.data.ortho_scale=size*1.4
  scene.camera=camera
  bpy.ops.object.light_add(type="AREA",location=center+Vector((size*.5,-size,size*1.5)))
  light=bpy.context.object
  light.data.energy=1100
  light.data.shape="DISK"
  light.data.size=size
  target=out/(name+"-"+lod+".png")
  scene.render.filepath=str(target)
  bpy.ops.render.render(write_still=True)
  results.append({"name":name,"lod":lod,"file":target.name,"triangles":variants[lod]["triangleCount"]})
(out/"render-manifest.json").write_text(json.dumps({"renderer":scene.render.engine,"device":"CPU","samples":32,"approved":False,"images":results},indent=2))
assert len(results)==15
print("PASS: 15 isolated Blender render PNGs")
