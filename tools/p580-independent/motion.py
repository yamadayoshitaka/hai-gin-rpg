"""Blender animation from measured, topology-matched targets; no legacy models."""
import bpy
from mathutils import Vector
from assy import inspect

REQUIRED={"joy","anger","sadness","fun","surprise","a","i","u","e","o","blink","closed","gaze"}

def morphs(objects, targets, registered):
    names=REQUIRED|set(registered)
    missing=names-set(targets)
    if missing:
        raise ValueError("Missing measured expressions: "+str(sorted(missing)))
    for name in sorted(names):
        if not targets[name]:
            raise ValueError("Empty expression: "+name)
        for part,positions in targets[name].items():
            obj=objects[part]
            if len(positions)!=len(obj.data.vertices):
                raise ValueError("Morph topology mismatch: "+part)
            if obj.data.shape_keys is None:
                obj.shape_key_add(name="Basis")
            key=obj.shape_key_add(name=name,from_mix=False)
            for v,p in zip(key.data,positions):
                v.co=Vector(p)
    return sorted(names)

def expression_clips(objects,names,hold=12):
    for obj in objects.values():
        keys=obj.data.shape_keys
        if keys is None:
            continue
        for name in names:
            key=keys.key_blocks.get(name)
            if key is None:
                continue
            action=bpy.data.actions.new(obj.name+"_"+name)
            keys.animation_data_create()
            keys.animation_data.action=action
            for block in keys.key_blocks:
                if block.name=="Basis":
                    continue
                for frame,value in ((1,0),(hold,1 if block==key else 0),(2*hold,0)):
                    block.value=value
                    block.keyframe_insert(data_path="value",frame=frame)
            track=keys.animation_data.nla_tracks.new()
            track.name=name
            track.strips.new(name,1,action)
            track.mute=True
            keys.animation_data.action=None
        for block in keys.key_blocks:
            if block.name!="Basis":
                block.value=0

def hair_motion(obj, root_indices, measured_offsets):
    if len(measured_offsets)!=len(obj.data.vertices):
        raise ValueError("Hair motion topology mismatch")
    roots=set(root_indices)
    if any(i<0 or i>=len(obj.data.vertices) for i in roots):
        raise ValueError("Invalid root index")
    if not roots:
        raise ValueError("Hair roots must be fixed")
    if obj.data.shape_keys is None:
        obj.shape_key_add(name="Basis")
    key=obj.shape_key_add(name="Sway",from_mix=False)
    for i,v in enumerate(key.data):
        if i not in roots:
            v.co+=Vector(measured_offsets[i])
    for frame,value in ((1,0),(13,1),(25,0)):
        key.value=value
        key.keyframe_insert(data_path="value",frame=frame)
    key.value=0.
    return {"fixed_roots":len(roots),"frames":25}

def audit_frames(objects, frames, allowed_pairs=()):
    scene=bpy.context.scene
    original=scene.frame_current
    reports=[]
    try:
        for frame in frames:
            scene.frame_set(frame)
            bpy.context.view_layer.update()
            bad=[r for r in inspect(objects,allowed_pairs) if not r["allowed_contact"]]
            reports.append({"frame":frame,"intersections":bad})
    finally:
        scene.frame_set(original)
    return {"frames":reports,"passed":not any(r["intersections"] for r in reports),
            "speech_sync_verified":False}


def speech_clip(objects, cues, fps):
    import math
    from speech_timeline import animate, VOWELS
    if not math.isfinite(fps) or fps<=0 or not cues:
        raise ValueError("Timed phoneme cues required")
    previous=0.
    for cue in cues:
        start,end=float(cue["start"]),float(cue["end"])
        if not (math.isfinite(start) and math.isfinite(end) and previous<=start<end):
            raise ValueError("Invalid phoneme timeline")
        if cue["phoneme"] not in VOWELS and cue["phoneme"]!="closed":
            raise ValueError("Unsupported phoneme")
        previous=end
    reports={}
    for obj in objects.values():
        keys=obj.data.shape_keys
        if not keys or not any(n in keys.key_blocks for n in ("a","i","u","e","o")):
            continue
        action=bpy.data.actions.new(obj.name+"_speech")
        keys.animation_data_create()
        keys.animation_data.action=action
        try:
            reports[obj.name]=animate(obj,cues,previous,fps)
            track=keys.animation_data.nla_tracks.new()
            track.name="speech"
            track.strips.new("speech",1,action)
            track.mute=True
        finally:
            keys.animation_data.action=None
            for k in keys.key_blocks:
                if k.name!="Basis": k.value=0.
    if not reports: raise ValueError("No animated mouth meshes")
    return {"cue_count":len(cues),"fps":fps,"parts":reports,"audio_alignment_verified":False}
