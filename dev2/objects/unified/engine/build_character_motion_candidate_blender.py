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
    output.mkdir(parents=True,exist_ok=True)
    specs={
        "fall":(24,{"spine":(-0.25,0,0),"left_arm":(-1.0,0,0.2),"right_arm":(-1.0,0,-0.2),"left_leg":(0.25,0,0),"right_leg":(0.15,0,0)}),
        "land":(18,{"spine":(0.35,0,0),"left_leg":(-0.6,0,0),"right_leg":(-0.6,0,0),"left_arm":(0.35,0,0),"right_arm":(0.35,0,0)}),
        "down":(30,{"spine":(1.1,0,0),"left_leg":(-0.5,0,0),"right_leg":(-0.45,0,0),"left_arm":(0.5,0,0),"right_arm":(0.5,0,0)}),
        "swim":(36,{"spine":(-0.15,0,0),"left_arm":(-0.95,0,0.2),"right_arm":(0.95,0,-0.2),"left_leg":(0.4,0,0),"right_leg":(-0.4,0,0)}),
        "recover":(36,{"spine":(1.1,0,0),"left_leg":(-0.5,0,0),"right_leg":(-0.45,0,0),"left_arm":(0.5,0,0),"right_arm":(0.5,0,0)})
    }
    contract_actions=[]
    for clip,(frames,pose) in specs.items():
        # Each export has exactly one active action, preventing GLTF clip ambiguity.
        action=bpy.data.actions.new(clip)
        rig.animation_data.action=action
        for bone in rig.pose.bones:
            bone.rotation_mode="XYZ"
            bone.rotation_euler=(0,0,0)
            bone.location=(0,0,0)
        for frame in (1,max(2,frames//2),frames):
            for bone_name,peak in pose.items():
                bone=rig.pose.bones[bone_name]
                if clip=="fall":
                    strength=0.6 if frame==1 else 1.0
                elif clip=="land":
                    strength=0.15 if frame==1 else (1.0 if frame<frames else 0.0)
                elif clip=="swim":
                    strength=math.sin((frame-1)*2*math.pi/(frames-1))
                elif clip=="down":
                    strength=0.0 if frame==1 else 1.0
                else:
                    strength=1.0 if frame==1 else (0.5 if frame<frames else 0.0)
                bone.rotation_euler=tuple(v*strength for v in peak)
                bone.keyframe_insert(data_path="rotation_euler",frame=frame,group=bone_name)
            root=rig.pose.bones["root"]
            root.location=(0,0,(-0.35 if clip=="down" else -0.18 if clip=="land" else 0)*strength)
            root.keyframe_insert(data_path="location",frame=frame,group="root")
        scene.frame_start=1;scene.frame_end=frames
        bpy.ops.object.select_all(action="DESELECT")
        rig.select_set(True)
        for obj in bpy.data.objects:
            if obj.type=="MESH":obj.select_set(True)
        bpy.context.view_layer.objects.active=rig
        glb=output/(clip+"_motion_candidate.glb")
        bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",use_selection=True,export_animations=True)
        contract_actions.append({"actionId":clip,"clipName":clip,"fps":30,"frames":frames,
                                 "animatedJoints":["root"]+list(pose),"events":[]})
        rig.animation_data.action=None
        # The GLTF exporter discovers all bpy.data.actions, not only the active\n        # rig action. Remove exported diagnostic actions before the next clip.\n        bpy.data.actions.remove(action,do_unlink=True)\n    contract={
        "schema":"dev2-character-action-audio-v1","objectId":"PERSON_MOTION_DIAGNOSTIC_UNREGISTERED",
        "approvalState":"candidate","approved":False,"placementAllowed":False,
        "skeleton":{"jointNames":[b[0] for b in bones]},
        "audio":[],"actions":contract_actions,
        "qualityReview":{"photoreal":False,"visualReview":"pending",
                         "riggingReview":"pending","audioSyncReview":"pending"},
        "notes":"Biomechanical key-pose diagnostic, not captured motion. No registry insertion or 2D placement."}
    (output/"motion_contract.json").write_text(json.dumps(contract,indent=2)+"\n",encoding="utf-8")
    print("DEV2_DIAGNOSTIC_CANDIDATES_CREATED",output)

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    build(args.output)
