"""Convert normalized action joint names to the existing mannequin Blender rig names.
No IK solver is implied; output is clamped in degrees for application to pose bones.
"""
from math import isfinite
from joint_combat_contract import LIMITS

ALIASES={"shoulder":"upper_arm","elbow":"forearm","wrist":"hand",
         "hip":"thigh","knee":"shin","ankle":"foot","toe":"toe",
         "neck":"neck","spine":"spine"}
# Contract's forearm pronation is separate from elbow flexion, but current rig
# lacks a distinct forearm twist bone. Do not overwrite elbow with that rotation.
UNSUPPORTED={"forearm"}

def map_pose_to_rig(joint_angles_deg):
    if not isinstance(joint_angles_deg,dict):raise ValueError("joint_angles_deg must be mapping")
    mapped={}
    omitted=[]
    for name,angles in joint_angles_deg.items():
        root,sep,side=name.partition(".")
        if root in UNSUPPORTED:
            if any(abs(float(v))>1e-8 for v in angles):omitted.append(name)
            continue
        if root not in ALIASES or (sep and side not in ("L","R")):raise ValueError("unknown action joint: "+name)
        if root in ("neck","spine") and sep:raise ValueError("central joint must not have side")
        if root not in ("neck","spine") and not sep:raise ValueError("bilateral joint missing side")
        if len(angles)!=3 or any(not isfinite(float(v)) for v in angles):raise ValueError("invalid angles")
        mapped_name=ALIASES[root]+("."+side if sep else "")
        if mapped_name in mapped:raise ValueError("duplicate target bone")
        mapped[mapped_name]=tuple(float(v) for v in angles)
    return {"rig_pose_deg":mapped,"unsupported_nonzero_joints":omitted,
            "runtime_ik_solved":False,"constraints_baked_into_glb":False}

def adapt_action(action,phase,profile="neutral",overrides=None):
    from humanoid_motion_retarget import retarget
    sampled=retarget(action,phase,profile,overrides)
    result=map_pose_to_rig(sampled["joint_angles_deg"])
    return {"action":action,"phase":phase,"profile":profile,**result,
            "ready_for_runtime":not result["unsupported_nonzero_joints"]}
