#!/usr/bin/env python3
"""Generate an explicitly unapproved rigged humanoid motion PoC with Blender.
Geometry is a diagnostic mannequin, NOT photoreal and NOT 2D-placeable.
Usage: blender -b --python build_character_motion_candidate_blender.py -- --output /tmp/dev2-character
"""
import argparse
import json
import math
import sys
from pathlib import Path

def build(output):
    import bpy
    from mathutils import Vector
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    scene=bpy.context.scene
    scene.render.fps=30
    arm=bpy.data.armatures.new("DEV2_HUMANOID_ARMATURE")
    rig=bpy.data.objects.new("DEV2_HUMANOID_RIG",arm)
    bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bones=[
        ("root",None,(0,0,0),(0,0,0.2)),
        ("spine","root",(0,0,0.2),(0,0,1.35)),
        ("neck","spine",(0,0,1.35),(0,0,1.55)),
        ("head","neck",(0,0,1.55),(0,0,1.85)),
        ("left_leg","root",(-0.16,0,0.9),(-0.16,0,0.12)),
        ("left_foot","left_leg",(-0.16,0,0.12),(-0.16,-0.23,0.12)),
        ("right_leg","root",(0.16,0,0.9),(0.16,0,0.12)),
        ("right_foot","right_leg",(0.16,0,0.12),(0.16,-0.23,0.12)),
        ("left_arm","spine",(-0.27,0,1.3),(-0.62,0,0.78)),
        ("right_arm","spine",(0.27,0,1.3),(0.62,0,0.78)),
    ]
    for name,parent,head,tail in bones:
        b=arm.edit_bones.new(name)
        b.head=head;b.tail=tail
        if parent:b.parent=arm.edit_bones[parent]
    bpy.ops.object.mode_set(mode="OBJECT")
    def segment(name,bone_name,center,scale):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12,ring_count=8,location=center)
        obj=bpy.context.object
        obj.name=name
        obj.scale=scale
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        group=obj.vertex_groups.new(name=bone_name)
        group.add(list(range(len(obj.data.vertices))),1.0,"REPLACE")
        mod=obj.modifiers.new("Armature","ARMATURE");mod.object=rig
        obj.parent=rig
    segment("Torso","spine",(0,0,1.05),(0.32,0.18,0.44))
    segment("Head","head",(0,0,1.7),(0.19,0.17,0.22))
    for side,x in (("left",-1),("right",1)):
        segment(side+"_leg",side+"_leg",(x*0.16,0,0.48),(0.13,0.13,0.41))
        segment(side+"_foot",side+"_foot",(x*0.16,-0.13,0.10),(0.14,0.25,0.10))
        segment(side+"_arm",side+"_arm",(x*0.43,0,1.05),(0.13,0.13,0.32))
    rig.animation_data_create()
    action=bpy.data.actions.new("WALK_DIAGNOSTIC_30F")
    rig.animation_data.action=action
    for frame in (1,8,15,22,30):
        t=(frame-1)/29*2*math.pi
        for name,phase,amp in (
            ("left_leg",0,0.36),("right_leg",math.pi,0.36),
            ("left_arm",math.pi,0.24),("right_arm",0,0.24)):
            pb=rig.pose.bones[name]
            pb.rotation_mode="XYZ"
            pb.rotation_euler=(math.sin(t+phase)*amp,0,0)
            pb.keyframe_insert(data_path="rotation_euler",frame=frame,group=name)
        root=rig.pose.bones["root"]
        root.location=(0,0,abs(math.sin(t))*0.025)
        root.keyframe_insert(data_path="location",frame=frame,group="root")
    scene.frame_start=1;scene.frame_end=30
    output.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    for obj in bpy.data.objects:
        if obj.type=="MESH":obj.select_set(True)
    bpy.context.view_layer.objects.active=rig
    glb=output/"character_motion_candidate.glb"
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",use_selection=True,export_animations=True)
    contract={
        "schema":"dev2-character-action-audio-v1","objectId":"PERSON_MOTION_DIAGNOSTIC_UNREGISTERED",
        "approvalState":"candidate","approved":False,"placementAllowed":False,
        "skeleton":{"jointNames":[b[0] for b in bones]},
        "audio":[],
        "actions":[{"actionId":"WALK_DIAGNOSTIC","clipName":"WALK_DIAGNOSTIC_30F",
                    "fps":30,"frames":30,"animatedJoints":["root","left_leg","right_leg","left_arm","right_arm"],
                    "events":[]}],
        "qualityReview":{"photoreal":False,"visualReview":"pending",
                         "riggingReview":"pending","audioSyncReview":"pending"},
        "notes":"Diagnostic geometry only. No registry insertion, no approval, no 2D placement."}
    (output/"motion_contract.json").write_text(json.dumps(contract,indent=2)+"\n",encoding="utf-8")
    print("DEV2_DIAGNOSTIC_CANDIDATE_CREATED",glb)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    build(args.output)
