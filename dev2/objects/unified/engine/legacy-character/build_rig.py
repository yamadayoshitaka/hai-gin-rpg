"""Run after mannequin generation: blender -b mannequin.blend -P build_rig.py -- input.json rigged.blend.
Input skeleton.joints: [{id,parent,head_mm,tail_mm}].
Input attachments: [{id,bone,position_mm}]. No inferred coordinates.
This stage creates bones and attachment markers, not skin weights.
"""
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Vector

def vec(p):
    if not isinstance(p,list) or len(p)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in p):
        raise ValueError("Invalid coordinate")
    return Vector([v/1000 for v in p])

def build(data):
    if data.get("unit")!="mm":
        raise ValueError("Expected mm")
    if bpy.context.scene.get("character_id")!=data["characterId"]:
        raise ValueError("Mannequin character mismatch")
    joints=data["skeleton"]["joints"]
    by_id={j["id"]:j for j in joints}
    if not joints or len(by_id)!=len(joints):
        raise ValueError("Missing or duplicate joints")
    ordered=[]
    pending=dict(by_id)
    while pending:
        ready=[k for k,j in pending.items() if j["parent"] is None or j["parent"] in ordered]
        if not ready:
            raise ValueError("Unknown parent or cycle")
        for k in ready:
            j=pending.pop(k)
            if (vec(j["head_mm"])-vec(j["tail_mm"])).length<1e-6:
                raise ValueError("Zero length bone: "+k)
            ordered.append(k)
    attachments=data["attachments"]
    names=set()
    for a in attachments:
        if a["id"] in names or a["bone"] not in by_id:
            raise ValueError("Invalid attachment")
        names.add(a["id"])
        vec(a["position_mm"])
    if bpy.data.objects.get("CharacterRig"):
        raise ValueError("Rig already exists")
    arm=bpy.data.armatures.new("CharacterRig")
    rig=bpy.data.objects.new("CharacterRig",arm)
    bpy.context.collection.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode="EDIT")
    for k in ordered:
        j=by_id[k]
        b=arm.edit_bones.new(k)
        b.head=vec(j["head_mm"])
        b.tail=vec(j["tail_mm"])
        if j["parent"] is not None:
            b.parent=arm.edit_bones[j["parent"]]
            b.use_connect=(b.head-b.parent.tail).length<1e-6
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    for a in attachments:
        obj=bpy.data.objects.new("attach_"+a["id"],None)
        bpy.context.collection.objects.link(obj)
        obj.empty_display_type="PLAIN_AXES"
        obj.empty_display_size=0.025
        obj.parent=rig
        obj.parent_type="BONE"
        obj.parent_bone=a["bone"]
        bpy.context.view_layer.update()
        obj.matrix_world.translation=vec(a["position_mm"])
        obj["attachment_id"]=a["id"]

if __name__=="__main__":
    source,target=sys.argv[sys.argv.index("--")+1:]
    build(json.loads(Path(source).read_text(encoding="utf-8")))
    Path(target).parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(target).resolve()))
