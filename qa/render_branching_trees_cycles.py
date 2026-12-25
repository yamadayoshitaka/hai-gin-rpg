#!/usr/bin/env python3
"""Cycles CPU review renders of unapproved branching trees."""
import bpy,json,sys,math
from pathlib import Path
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
root=Path(args[0]);lod_filter=args[1] if len(args)>1 else None
manifest=json.loads((root/"tree-manifest.json").read_text())
assert manifest["approved"] is False and manifest["registryMutation"] is False
out=root/"renders";out.mkdir(exist_ok=True)
for item in manifest["models"]:
 if lod_filter and item["lod"]!=lod_filter:continue
 bpy.ops.wm.read_factory_settings(use_empty=True)
 scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.device="CPU";scene.cycles.samples=24;scene.cycles.use_denoising=True
 scene.render.threads_mode="FIXED";scene.render.threads=2
 scene.render.resolution_x=480;scene.render.resolution_y=480;scene.render.resolution_percentage=100
 scene.render.image_settings.file_format="PNG"
 bpy.ops.import_scene.gltf(filepath=str(root/item["file"]))
 objects=[x for x in scene.objects if x.type=="MESH"]
 assert objects
 pts=[o.matrix_world @ Vector(c) for o in objects for c in o.bound_box]
 lo=Vector(tuple(min(p[i] for p in pts) for i in range(3)))
 hi=Vector(tuple(max(p[i] for p in pts) for i in range(3)))
 center=(lo+hi)/2;span=max((hi-lo).length,1)
 bpy.ops.object.camera_add(location=center+Vector((span*1.05,-span*1.35,span*.65)))
 camera=bpy.context.object;camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
 camera.data.type="ORTHO";camera.data.ortho_scale=span*1.25;scene.camera=camera
 bpy.ops.object.light_add(type="AREA",location=center+Vector((span*.6,-span*.5,span)))
 bpy.context.object.data.energy=900;bpy.context.object.data.size=span
 if scene.world is None: scene.world=bpy.data.worlds.new("ReviewWorld")
 scene.world.color=(.23,.23,.23)
 scene.render.filepath=str(out/(item["name"]+"-"+item["lod"]+".png"))
 bpy.ops.render.render(write_still=True)
assert all((out/(name+"-"+lod+".png")).is_file() for name in ("broadleaf_tree","conifer_tree") for lod in ((lod_filter,) if lod_filter else ("near","mid","far")))
print("PASS: 6 Cycles tree images")
