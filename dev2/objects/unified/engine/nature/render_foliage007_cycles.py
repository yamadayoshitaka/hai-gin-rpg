"""Render exported Foliage007 LOD GLBs in Cycles; review-only, never approve."""
import argparse
import json
import math
import sys
from pathlib import Path
import bpy
from mathutils import Vector

p=argparse.ArgumentParser()
p.add_argument("--models",type=Path,required=True)
p.add_argument("--output",type=Path,required=True)
args=p.parse_args(sys.argv[sys.argv.index("--")+1:])
args.output.mkdir(parents=True,exist_ok=True)
results=[]
for level in ("near","mid","far"):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    file=args.models/(level+".glb")
    if not file.exists(): raise FileNotFoundError(file)
    bpy.ops.import_scene.gltf(filepath=str(file))
    objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    if not objects: raise ValueError("GLB contains no mesh: "+level)
    # Diagnostic: compare original imported GLB against shadow-disabled cards.
    # Blender object shadow flags do not survive glTF export.
    scene=bpy.context.scene
    scene.render.engine="CYCLES"
    scene.cycles.samples=24
    scene.cycles.use_denoising=True
    scene.render.resolution_x=900
    scene.render.resolution_y=700
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    world=bpy.data.worlds.new("Review world")
    scene.world=world
    world.use_nodes=True
    world.node_tree.nodes.get("Background").inputs["Color"].default_value=(0.45,0.55,0.65,1)
    world.node_tree.nodes.get("Background").inputs["Strength"].default_value=0.8
    ground=bpy.data.materials.new("Neutral ground")
    ground.diffuse_color=(0.25,0.27,0.22,1)
    bpy.ops.mesh.primitive_plane_add(size=5)
    plane=bpy.context.object
    plane.name="REVIEW_ONLY_ground"
    plane.data.materials.append(ground)
    plane.location.z=-0.015
    light_data=bpy.data.lights.new("Softbox","AREA")
    light_obj=bpy.data.objects.new("Softbox",light_data)
    scene.collection.objects.link(light_obj)
    light_obj.location=(0.1,-2.0,3.0)
    light_data.energy=500
    light_data.shape="DISK"
    light_data.size=4.0
    for shadow_mode in ("original","no-card-shadows","unlit-alpha"):
      # Diagnostic only: replace PBR with unlit color+alpha using imported
      # image nodes. If black blobs vanish, isolate PBR/backface lighting.
      if shadow_mode == "unlit-alpha":
        for o in objects:
          for slot in o.material_slots:
            original = slot.material
            if not original or not original.use_nodes: continue
            textures = [n for n in original.node_tree.nodes if n.type == "TEX_IMAGE"]
            if not textures: continue
            base = next((n for n in textures if n.image and n.image.channels == 4),textures[0])
            mat=bpy.data.materials.new("DIAGNOSTIC_UNLIT_ALPHA")
            mat.use_nodes=True
            nodes=mat.node_tree.nodes
            nodes.clear()
            tex=nodes.new("ShaderNodeTexImage")
            tex.image=base.image
            emission=nodes.new("ShaderNodeEmission")
            transparent=nodes.new("ShaderNodeBsdfTransparent")
            mix=nodes.new("ShaderNodeMixShader")
            output=nodes.new("ShaderNodeOutputMaterial")
            greater=nodes.new("ShaderNodeMath")
            greater.operation="GREATER_THAN"
            greater.inputs[1].default_value=0.38
            links=mat.node_tree.links
            links.new(tex.outputs["Color"],emission.inputs["Color"])
            links.new(tex.outputs["Alpha"],greater.inputs[0])
            links.new(greater.outputs[0],mix.inputs[0])
            links.new(transparent.outputs[0],mix.inputs[1])
            links.new(emission.outputs[0],mix.inputs[2])
            links.new(mix.outputs[0],output.inputs["Surface"])
            slot.material=mat
      for o in objects:
        o.visible_shadow = shadow_mode == "original"
      for distance in ("close","medium","far"):
          cam_data=bpy.data.cameras.new("ReviewCamera")
          cam=bpy.data.objects.new("ReviewCamera",cam_data)
          scene.collection.objects.link(cam)
          radius={"close":1.4,"medium":2.8,"far":5.0}[distance]
          cam.location=(radius*0.85,-radius*1.2,radius*0.65)
          target=Vector((0,0,0.10))
          cam.rotation_euler=(target-Vector(cam.location)).to_track_quat("-Z","Y").to_euler()
          cam_data.type="ORTHO"
          cam_data.ortho_scale={"close":1.4,"medium":2.8,"far":5.0}[distance]
          scene.camera=cam
          out=args.output/(level+"-"+distance+"-"+shadow_mode+".png")
          scene.render.filepath=str(out)
          bpy.ops.render.render(write_still=True)
          results.append({"level":level,"distance":distance,"shadowMode":shadow_mode,"file":out.name,"bytes":out.stat().st_size})
          bpy.data.objects.remove(cam,do_unlink=True)
(args.output/"review.json").write_text(json.dumps({"source":"exported GLBs","renderer":"Cycles","approved":False,"visualApproved":False,"renders":results},indent=2)+"\n")
print("CYCLES_REVIEW_ONLY",len(results))
