#!/usr/bin/env python3
"""Generate modular three-layer road and guardrail diagnostic GLBs (unapproved).
Blender: blender -b --python SCRIPT -- --output /tmp/dev2-road
"""
import argparse,json,math,sys
from pathlib import Path

def build(output):
 import bpy
 output.mkdir(parents=True,exist_ok=True)
 def material(name,color,rough=.8,metal=0):
  m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
  p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*color,1)
  p.inputs["Roughness"].default_value=rough;p.inputs["Metallic"].default_value=metal
  return m
 gravel=material("ROAD_GRAVEL_PBR_PLACEHOLDER",(0.32,.30,.27))
 soil=material("ROAD_SUBGRADE_PBR_PLACEHOLDER",(.22,.18,.13))
 grass=material("ROAD_SHOULDER_PBR_PLACEHOLDER",(.14,.24,.09))
 wood=material("WOOD_GRAIN_PBR_PLACEHOLDER",(.25,.13,.06))
 iron=material("IRON_PBR_PLACEHOLDER",(.22,.23,.25),.42,.8)
 def box(name,loc,scale,mat,bevel=0):
  bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name
  o.dimensions=scale;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
  o.data.materials.append(mat)
  if bevel:
   mod=o.modifiers.new("Real silhouette bevel","BEVEL");mod.width=bevel;mod.segments=3
   bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier=mod.name)
  return o
 def export(name):
  bpy.ops.export_scene.gltf(filepath=str(output/(name+".glb")),export_format="GLB",export_animations=False,export_apply=True)
  bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
 def road(name,curve=False):
  # Ground foundation, road surface, and independent roadside 3D vegetation.
  # Curve geometry is deliberately segmented; continuity must be validated later.
  segments=12
  for i in range(segments):
   t=i/(segments-1);cx=math.sin(t*1.1)*1.6 if curve else 0
   z=-6+(i+.5);angle=math.atan(1.6*1.1/12*math.cos(t*1.1)) if curve else 0
   for suffix,y,h,w,mat in [("base",-.15,.30,4.8,soil),("surface",.02,.06,4.1,gravel)]:
    o=box(f"{name}_{suffix}_{i}",(cx,y,z),(w,h,1.02),mat);o.rotation_euler[1]=angle
   for side in [-1,1]:
    x=cx+side*2.6
    box(f"{name}_shoulder_{i}_{side}",(x,.07,z),(.6,.11,.85),grass)
  export(name)
 def guardrail():
  # One reusable 4m section: rounded wood rails/posts + steel joint collars.
  for z in [-1.9,1.9]:
   box("post_"+str(z),(0,.73,z),(.24,1.46,.24),wood,.045)
   box("steel_foot_"+str(z),(0,.08,z),(.38,.16,.38),iron,.02)
  for y in [.82,1.27]:
   box("rail_"+str(y),(0,y,0),(.19,.19,4.15),wood,.04)
   for z in [-1.9,1.9]:
    box("bolted_sleeve_"+str(y)+"_"+str(z),(0,y,z),(.26,.24,.32),iron,.018)
  for z in [-2.08,2.08]:
   box("end_cap_"+str(z),(0,1.27,z),(.23,.23,.08),iron,.025)
  export("GUARDRAIL_MODULAR_SECTION")
 road("ROAD_STRAIGHT_THREE_LAYER")
 road("ROAD_CURVE_THREE_LAYER",True)
 guardrail()
 (output/"candidate-manifest.json").write_text(json.dumps({
  "status":"candidate","approved":False,"placementAllowed":False,
  "glbs":["ROAD_STRAIGHT_THREE_LAYER.glb","ROAD_CURVE_THREE_LAYER.glb","GUARDRAIL_MODULAR_SECTION.glb"],
  "source":"original Blender procedural geometry",
  "pbr":"placeholder node materials only; licensed photo PBR textures pending",
  "qualityGate":["photo_pbr_missing","visual_review_missing","mobile_gpu_missing","seam_and_joint_review_missing"],
  "destruction":"material-level breakability definition only; fracture meshes pending"
 },indent=2)+"\n")
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True)
 a=p.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
 build(a.output)
