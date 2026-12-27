"""Inspect Blender mannequin rig and its anatomical action contract.
Run after build() and before export; never marks a prototype as photoreal approved.
"""
from action_rig_adapter import adapt_action
from rig_joint_limits import bone_joint

REQUIRED=("root","pelvis","spine","chest","neck","head",
          "upper_arm.L","upper_arm.R","forearm.L","forearm.R",
          "hand.L","hand.R","thigh.L","thigh.R","shin.L","shin.R",
          "foot.L","foot.R","toe.L","toe.R")

def audit_rig(rig,sex):
    bones={p.name:p for p in rig.pose.bones}
    missing=[n for n in REQUIRED if n not in bones]
    unconstrained=[n for n,p in bones.items() if bone_joint(n) is not None and
                   not any(c.type=="LIMIT_ROTATION" and c.name=="AnatomicalROM" for c in p.constraints)]
    profile="female_default" if sex=="female" else "male_default"
    sample=adapt_action("walk",0.25,profile)
    unmapped=[n for n in sample["rig_pose_deg"] if n not in bones]
    result={"rig_bones":len(bones),"missing_required_bones":missing,
            "missing_joint_constraints":unconstrained,
            "unmapped_walk_bones":unmapped,
            "runtime_ik_solved":False,"photoreal_approved":False}
    if missing or unconstrained or unmapped:raise ValueError("mannequin rig contract failure: "+str(result))
    return result
