#!/usr/bin/env python3
"""Build unapproved fall/land/swim/drown clips on the EXISTING commander skeleton.
Blender: blender -b --python build_commander_physics_clips.py -- --input master.glb --output out/
Does not alter the source GLB, master registry, approvals or published assets.
"""
import argparse
import json
import math
import sys
from pathlib import Path

MOTIONS = {
    "fall": (24, {"spine03": (0.16,0,0), "spine04": (0.12,0,0),
                  "upperarm01L": (-0.35,0,0.20), "upperarm01R": (-0.35,0,-0.20),
                  "upperleg01L": (0.10,0,0), "upperleg01R": (-0.08,0,0)}),
    "land": (18, {"spine03": (0.26,0,0), "spine04": (0.12,0,0),
                  "upperleg01L": (-0.30,0,0), "upperleg01R": (-0.30,0,0),
                  "lowerleg01L": (0.45,0,0), "lowerleg01R": (0.45,0,0)}),
    "swim": (36, {"spine03": (0.12,0,0), "upperarm01L": (-0.6,0,0),
                  "upperarm01R": (0.6,0,0), "upperleg01L": (0.25,0,0),
                  "upperleg01R": (-0.25,0,0)}),
    "drown": (45, {"spine03": (0.34,0,0.10), "spine04": (0.18,0,0),
                   "upperarm01L": (-0.70,0,0.28), "upperarm01R": (-0.70,0,-0.28),
                   "upperleg01L": (0.12,0,0), "upperleg01R": (-0.12,0,0)}),
}
REQUIRED = {"spine03","spine04","upperarm01L","upperarm01R",
            "upperleg01L","upperleg01R","lowerleg01L","lowerleg01R"}

def build(source, output):
    # Validate the real source GLB before launching an expensive Blender import.
    from preflight_commander_physics import inspect
    inspect(source)
    import bpy
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(source))
    rigs=[obj for obj in bpy.data.objects if obj.type=="ARMATURE"]
    if not rigs:
        raise RuntimeError("source GLB contains no armature")
    # A single source armature is required for exact clip names and deterministic
    # binding. Multi-armature GLBs need a dedicated mapping before export.
    if len(rigs)!=1:
        raise RuntimeError(f"expected exactly one armature, found {len(rigs)}; retarget mapping required")
    names=[set(b.name for b in rig.pose.bones) for rig in rigs]
    if any(not REQUIRED.issubset(n) for n in names):
        raise RuntimeError("commander rig is missing required motion bones")
    scene=bpy.context.scene
    scene.render.fps=30
    output.mkdir(parents=True,exist_ok=True)
    report={"approved":False,"source":str(source),"sourceArmatures":len(rigs),
            "candidateOnly":True,"clips":[],"review":"visual_and_skinning_pending"}
    # Prevent imported source actions from leaking into candidate exports.
    for rig in rigs:
        rig.animation_data_create()
        rig.animation_data.action=None
        for track in list(rig.animation_data.nla_tracks):
            rig.animation_data.nla_tracks.remove(track)
    for motion,(frames,targets) in MOTIONS.items():
        for rig in rigs:
            rig.animation_data_create()
            for bone in rig.pose.bones:
                bone.rotation_mode="QUATERNION"
                bone.rotation_quaternion=(1,0,0,0)
            action=bpy.data.actions.new(motion)
            rig.animation_data.action=action
            for frame in (1,frames//4,frames//2,3*frames//4,frames):
                t=(frame-1)/max(1,frames-1)
                if motion=="fall":
                    factor=math.sin(t*math.pi)*0.65+0.35
                elif motion=="land":
                    factor=math.sin(t*math.pi)
                elif motion=="drown":
                    factor=min(1.0,t*2.5)*(0.75+0.25*math.sin(t*5*math.pi))
                else:
                    factor=math.sin(t*2*math.pi)
                for bone_name,rotation in targets.items():
                    bone=rig.pose.bones[bone_name]
                    from mathutils import Euler
                    bone.rotation_quaternion=Euler(tuple(v*factor for v in rotation),"XYZ").to_quaternion()
                    bone.keyframe_insert(data_path="rotation_quaternion",frame=frame,group=bone_name)
        scene.frame_start=1
        scene.frame_end=frames
        # Export a separate candidate per clip to avoid silently mixing
        # unrelated imported source animations into the approval path.
        for rig in rigs:
            for track in list(rig.animation_data.nla_tracks):
                rig.animation_data.nla_tracks.remove(track)
        bpy.ops.object.select_all(action="DESELECT")
        for obj in bpy.data.objects:
            if obj.type in {"MESH","ARMATURE"}:
                obj.select_set(True)
        bpy.context.view_layer.objects.active=rigs[0]
        path=output/(motion+"_commander_rig_unapproved.glb")
        bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",
                                  use_selection=True,export_animations=True,
                                  export_nla_strips=False,export_force_sampling=True)
        # Validate the actual exported binary, not just Blender's in-memory action.
        import struct
        raw=path.read_bytes()
        if len(raw)<20 or raw[:4]!=b"glTF":
            raise RuntimeError(f"{motion}: exported file is not GLB")
        json_size,chunk_type=struct.unpack_from("<II",raw,12)
        if chunk_type!=0x4e4f534a or 20+json_size>len(raw):
            raise RuntimeError(f"{motion}: invalid GLB JSON chunk")
        document=json.loads(raw[20:20+json_size])
        exported_names={item.get("name") for item in document.get("animations",[])}
        if motion not in exported_names:
            raise RuntimeError(f"{motion}: required animation missing from exported GLB: {exported_names}")
        if not document.get("skins"):
            raise RuntimeError(f"{motion}: exported GLB has no skinned mesh")
        if exported_names!={motion}:
            raise RuntimeError(f"{motion}: source animations leaked into candidate: {exported_names}")
        exported_nodes=document.get("nodes",[])
        exported_skins=document.get("skins",[])
        exported_joint_sets=[
            {exported_nodes[i].get("name") for i in skin.get("joints",[])}
            for skin in exported_skins
        ]
        # glTF skins contain deform joints, not necessarily every Blender pose bone.
        # Compare the actual source GLB skin joint names, not the full pose-bone set.
        source_raw=source.read_bytes()
        source_json_size,source_chunk_type=struct.unpack_from("<II",source_raw,12)
        if source_chunk_type!=0x4e4f534a:
            raise RuntimeError("source GLB JSON chunk missing")
        source_document=json.loads(source_raw[20:20+source_json_size])
        source_nodes=source_document.get("nodes",[])
        source_joint_sets=[
            {source_nodes[i].get("name") for i in skin.get("joints",[])}
            for skin in source_document.get("skins",[])
        ]
        if not any(source_joints==exported_joints for source_joints in source_joint_sets for exported_joints in exported_joint_sets):
            raise RuntimeError(f"{motion}: exported skin joints differ from source GLB skin")

        report["clips"].append({"motion":motion,"file":path.name,
                                "frames":frames,"fps":30,
                                "approval":"unapproved_candidate"})
    (output/"commander_physics_clip_report.json").write_text(
        json.dumps(report,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    print("DEV2_COMMANDER_RIG_CANDIDATES_BUILT",len(report["clips"]))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--input",type=Path,required=True)
    parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    build(args.input,args.output)
