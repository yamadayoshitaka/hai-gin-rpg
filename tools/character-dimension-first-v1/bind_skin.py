"""blender -b rigged.blend -P bind_skin.py -- input.json skinned.blend
skin.meshes: [{id,weights:[{bone:weight,...},...]}]
skeleton.joints[].limits_deg: [[min,max],[min,max],[min,max]]
Weights follow mannequin vertex order. No automatic guessed weights.
"""
import bpy
import json
import math
import sys
from pathlib import Path

def bind(data):
    if data.get("unit")!="mm" or bpy.context.scene.get("character_id")!=data["characterId"]:
        raise ValueError("Input mismatch")
    rig=bpy.data.objects["CharacterRig"]
    if rig.type!="ARMATURE":
        raise ValueError("Invalid rig")
    bones=set(rig.pose.bones.keys())
    plans=[]
    seen=set()
    for entry in data["skin"]["meshes"]:
        name=entry["id"]
        obj=bpy.data.objects[name]
        if name in seen or obj.type!="MESH" or obj.vertex_groups or any(m.type=="ARMATURE" for m in obj.modifiers):
            raise ValueError("Invalid or already bound mesh: "+name)
        seen.add(name)
        weights=entry["weights"]
        if len(weights)!=len(obj.data.vertices):
            raise ValueError("Vertex count mismatch: "+name)
        for row in weights:
            if not row or any(k not in bones or type(v) not in (int,float) or not math.isfinite(v) or v<0 or v>1 for k,v in row.items()) or abs(sum(row.values())-1)>1e-5:
                raise ValueError("Invalid weights: "+name)
        plans.append((obj,weights))
    expected={s["id"] for s in data["body"]["sections"]}
    if seen!=expected:
        raise ValueError("Skin coverage must match all body sections")
    limits=[]
    for j in data["skeleton"]["joints"]:
        b=rig.pose.bones[j["id"]]
        axes=j["limits_deg"]
        if len(axes)!=3:
            raise ValueError("Expected three rotation axes")
        for pair in axes:
            if len(pair)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in pair) or not -180<=pair[0]<=0<=pair[1]<=180:
                raise ValueError("Invalid joint limits")
        limits.append((b,axes))
    for obj,weights in plans:
        groups={k:obj.vertex_groups.new(name=k) for k in sorted({k for row in weights for k in row})}
        for i,row in enumerate(weights):
            for k,w in row.items():
                if w>0:
                    groups[k].add([i],w,"REPLACE")
        mod=obj.modifiers.new("CharacterSkin","ARMATURE")
        mod.object=rig
        mod.use_deform_preserve_volume=True
    for b,axes in limits:
        b.rotation_mode="XYZ"
        c=b.constraints.new("LIMIT_ROTATION")
        c.name="DesignJointLimits"
        c.owner_space="LOCAL"
        c.use_transform_limit=True
        for axis,pair in zip("xyz",axes):
            setattr(c,"use_limit_"+axis,True)
            setattr(c,"min_"+axis,math.radians(pair[0]))
            setattr(c,"max_"+axis,math.radians(pair[1]))
    bpy.context.view_layer.update()

if __name__=="__main__":
    source,target=sys.argv[sys.argv.index("--")+1:]
    bind(json.loads(Path(source).read_text(encoding="utf-8")))
    Path(target).parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(target).resolve()))
