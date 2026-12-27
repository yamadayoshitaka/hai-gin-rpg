"""Apply gameplay-safe local Euler constraints to existing Blender mannequin rig.
Axis convention: local X flexion, Y abduction, Z axial rotation.
These are approximate animation limits, NOT clinical range-of-motion measurements.
Retargeted animations must respect the same bone axes; IK/foot grounding is separate.
"""
from math import radians
from joint_combat_contract import LIMITS

BONE_TO_JOINT={
 "neck":"neck","spine":"spine",
 "upper_arm":"shoulder","forearm":"elbow","hand":"wrist",
 "thigh":"hip","shin":"knee","foot":"ankle","toe":"toe"
}
def bone_joint(name):
    if name in BONE_TO_JOINT:return BONE_TO_JOINT[name]
    root=name.rsplit(".",1)[0]
    return BONE_TO_JOINT.get(root)

def expected_constraint_count(names):
    return sum(bone_joint(n) is not None for n in names)

def apply_joint_constraints(rig):
    """Call from Blender object mode after edit bones exist."""
    count=0
    for pb in rig.pose.bones:
        joint=bone_joint(pb.name)
        if joint is None:continue
        pb.rotation_mode="XYZ"
        c=pb.constraints.new("LIMIT_ROTATION")
        c.name="AnatomicalROM"
        c.owner_space="LOCAL"
        for axis,(low,high) in zip("xyz",LIMITS[joint]):
            setattr(c,"use_limit_"+axis,True)
            setattr(c,"min_"+axis,radians(low))
            setattr(c,"max_"+axis,radians(high))
        count+=1
    if count!=expected_constraint_count([p.name for p in rig.pose.bones]):
        raise AssertionError("joint constraints incomplete")
    return count
