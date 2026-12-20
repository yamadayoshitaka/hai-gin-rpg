"""Run with Blender -b input.blend -P this_script.py -- rig.json output.blend.
Rig mapping must be calibrated against the actual product skeleton.
"""
import bpy
import json
import math
import sys
from pathlib import Path
from mathutils import Quaternion, Vector
sys.path.insert(0, str(Path(__file__).resolve().parent))
from product_recovery_motion import MOTIONS, validate

def bake(rig, config):
    validate()
    fps = config.get("fps", 30)
    bpy.context.scene.render.fps = fps
    bindings = config["bindings"]
    required = {"trunk", "hip", "knee", "elbow"}
    if not required.issubset(bindings):
        raise ValueError("Incomplete anatomical bindings")
    for name, motion in MOTIONS.items():
        if bpy.data.actions.get(name):
            raise ValueError("Refusing to overwrite action " + name)
        action = bpy.data.actions.new(name)
        action.use_fake_user = True
        rig.animation_data_create().action = action
        for bone in rig.pose.bones:
            bone.matrix_basis.identity()
        for pose in motion["poses"]:
            frame = 1 + round(pose.time * fps)
            for semantic in required:
                for binding in bindings[semantic]:
                    bone = rig.pose.bones[binding["bone"]]
                    axis = binding.get("direction_axes", {}).get(motion["direction"], binding["axis"])
                    axis = Vector(axis)
                    if binding.get("axis_space") == "armature":
                        axis = bone.bone.matrix_local.to_3x3().inverted() @ axis
                    if axis.length < 1e-6:
                        raise ValueError("Invalid rotation axis")
                    bone.rotation_mode = "QUATERNION"
                    bone.rotation_quaternion = Quaternion(axis.normalized(), math.radians(getattr(pose, semantic) * binding.get("sign", 1)))
                    bone.keyframe_insert(data_path="rotation_quaternion", frame=frame, group=bone.name)
        rig.animation_data.action = None
    return len(MOTIONS)

if __name__ == "__main__":
    config_path, output = sys.argv[sys.argv.index("--")+1:]
    config = json.loads(Path(config_path).read_text())
    rig = bpy.data.objects[config["armature"]]
    if rig.type != "ARMATURE":
        raise ValueError("Expected armature")
    if Path(output).resolve() == Path(bpy.data.filepath).resolve():
        raise ValueError("Input overwrite prohibited")
    print("Generated actions:", bake(rig, config))
    bpy.ops.wm.save_as_mainfile(filepath=str(Path(output).resolve()))
