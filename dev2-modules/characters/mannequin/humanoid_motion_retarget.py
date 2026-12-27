"""Reusable humanoid motion retargeting contract for DEV2.
All angles in degrees; animation samples are normalized, independent of body sex.
Per-character morphology and gait profiles change the resulting pose.
This is a kinematic parameter layer, not a solved IK/skin deformation runtime.
"""
from dataclasses import dataclass,asdict
from math import sin,cos,pi
import json
from joint_combat_contract import skeleton_limits,clamp_pose

@dataclass(frozen=True)
class BodyProfile:
    id:str
    pelvis_width:float
    shoulder_width:float
    leg_length:float
    arm_length:float
    stride_scale:float
    pelvic_sway:float
    torso_counter_rotation:float
    foot_toe_out:float
    cadence_scale:float

PROFILES={
    "female_default":BodyProfile("female_default",1.08,.94,.98,.98,.96,1.08,1.0,4.0,1.02),
    "male_default":BodyProfile("male_default",.96,1.09,1.04,1.04,1.04,.94,1.06,7.0,.98),
    "neutral":BodyProfile("neutral",1,1,1,1,1,1,1,5,1),
    "long_stride":BodyProfile("long_stride",1,1,1.1,1,1.18,.9,1.05,5,.95),
    "short_stride":BodyProfile("short_stride",1,1,.9,1,.85,1.1,.95,5,1.12)
}
ACTIONS=("idle","walk","run","crouch","jump","turn","reach","attack","block","interact")
JOINTS={j.name:j for j in skeleton_limits()}
def sample_action(action,phase):
    """Normalized reusable action. Placeholder cycles; production authored clips can replace it."""
    if action not in ACTIONS:raise ValueError("unsupported action")
    if not 0<=phase<=1:raise ValueError("phase outside [0,1]")
    s=sin(2*pi*phase)
    pose={name:(0.0,0.0,0.0) for name in JOINTS}
    if action in ("walk","run"):
        amplitude=27 if action=="walk" else 45
        for side,sign in (("L",1),("R",-1)):
            hip=amplitude*s*sign
            pose["hip."+side]=(hip,0,0)
            pose["knee."+side]=(max(0,-hip)*1.15,0,0)
            pose["ankle."+side]=(-hip*.30,0,0)
            pose["shoulder."+side]=(-hip*.55,0,0)
            pose["elbow."+side]=(18 if action=="walk" else 45,0,0)
    elif action=="crouch":
        for side in ("L","R"):
            pose["hip."+side]=(65,0,0)
            pose["knee."+side]=(90,0,0)
            pose["ankle."+side]=(-15,0,0)
    elif action=="jump":
        for side in ("L","R"):
            pose["hip."+side]=(25,0,0)
            pose["knee."+side]=(45,0,0)
            pose["shoulder."+side]=(75,0,0)
    elif action in ("reach","attack","block","interact"):
        pose["shoulder.R"]=(80,15,0)
        pose["elbow.R"]=(35,0,0)
        pose["wrist.R"]=(10,0,0)
    elif action=="turn":
        pose["spine"]=(0,0,30*s)
    return pose
def retarget(action,phase,profile="neutral",overrides=None):
    if profile not in PROFILES:raise ValueError("unknown profile")
    body=PROFILES[profile]
    pose=sample_action(action,phase)
    overrides=overrides or {}
    if not isinstance(overrides,dict):raise ValueError("overrides must be mapping")
    for name,angles in overrides.items():
        if name not in JOINTS or len(angles)!=3:raise ValueError("invalid joint override")
        pose[name]=tuple(float(a) for a in angles)
    output={}
    for name,angles in pose.items():
        x,y,z=angles
        if action in ("walk","run"):
            if name.startswith(("hip.","knee.","ankle.")):x*=body.stride_scale
            if name.startswith(("shoulder.","elbow.")):x*=body.arm_length/body.leg_length
            if name=="spine":z*=body.torso_counter_rotation
        output[name]=clamp_pose(JOINTS[name],(x,y,z))
    cycle=2*pi*phase
    return {"action":action,"phase":phase,"profile":profile,"joint_angles_deg":output,
            "root_motion":{"pelvis_lateral":body.pelvic_sway*.015*sin(cycle) if action in ("walk","run") else 0,
                           "pelvis_yaw_deg":body.torso_counter_rotation*3*sin(cycle) if action in ("walk","run") else 0},
            "foot_toe_out_deg":body.foot_toe_out,
            "runtime_ik_solved":False,"skin_deformation_verified":False}
if __name__=="__main__":
    print(json.dumps(retarget("walk",.25,"female_default"),indent=2))
