"""DEV2 mannequin joint limits and sword-sweep collision contract.
Degrees, local anatomical joint axes. Approximate gameplay defaults, not clinical ROM.
The hit test sweeps blade samples between previous and current pose to avoid tunneling.
"""
from dataclasses import dataclass,asdict
from math import sqrt
import json

@dataclass(frozen=True)
class Joint:
    name:str
    parent:str
    flexion:tuple
    abduction:tuple
    twist:tuple
    axis_order:str="XYZ"
    ik_chain:int=0

LIMITS={
 "neck":((-45,60),(-45,45),(-75,75)),
 "spine":((-35,55),(-35,35),(-45,45)),
 "shoulder":((-60,170),(-30,170),(-90,90)),
 "elbow":((0,145),(0,0),(-5,5)),
 "forearm":((0,0),(0,0),(-85,85)),
 "wrist":((-70,75),(-25,35),(-15,15)),
 "hip":((-30,120),(-40,45),(-45,45)),
 "knee":((0,145),(0,0),(-5,5)),
 "ankle":((-45,25),(-25,25),(-20,20)),
 "toe":((-30,60),(-10,10),(-10,10))
}
def skeleton_limits():
    result=[Joint("spine","pelvis",*LIMITS["spine"]),Joint("neck","chest",*LIMITS["neck"])]
    for side in ("L","R"):
        for name,parent,chain in (("shoulder","chest",3),("elbow","shoulder",2),
                                  ("forearm","elbow",0),("wrist","forearm",1),
                                  ("hip","pelvis",3),("knee","hip",2),
                                  ("ankle","knee",1),("toe","ankle",0)):
            result.append(Joint(name+"."+side,parent+("."+side if parent not in ("chest","pelvis") else ""),*LIMITS[name],ik_chain=chain))
    return result
def clamp_pose(joint,angles):
    return tuple(max(low,min(high,float(angle))) for angle,(low,high) in zip(angles,(joint.flexion,joint.abduction,joint.twist)))
def dist_point_segment(p,a,b):
    ab=tuple(b[i]-a[i] for i in range(3))
    ap=tuple(p[i]-a[i] for i in range(3))
    denom=sum(v*v for v in ab)
    t=max(0.0,min(1.0,sum(ap[i]*ab[i] for i in range(3))/denom)) if denom>1e-12 else 0.0
    q=tuple(a[i]+t*ab[i] for i in range(3))
    return sqrt(sum((p[i]-q[i])**2 for i in range(3)))
def sword_sweep_hits(previous,current,target_center,target_radius,blade_radius=0.025,blade_samples=12,time_samples=12):
    """Conservative sampled swept blade vs spherical target. Not exact CCD.
    previous/current each (hilt_xyz,tip_xyz); interpolate blade and time.
    """
    if target_radius<0 or blade_radius<0 or blade_samples<1 or time_samples<1:raise ValueError("invalid collision dimensions")
    if any(len(x)!=3 for x in (*previous,*current,(target_center,))):raise ValueError("expected xyz")
    for tstep in range(time_samples+1):
        t=tstep/time_samples
        h=tuple(previous[0][i]*(1-t)+current[0][i]*t for i in range(3))
        tip=tuple(previous[1][i]*(1-t)+current[1][i]*t for i in range(3))
        if dist_point_segment(target_center,h,tip)<=target_radius+blade_radius:
            return {"hit":True,"normalized_time":t,"distance_threshold":target_radius+blade_radius}
    return {"hit":False,"normalized_time":None,"distance_threshold":target_radius+blade_radius}
def validate():
    j=skeleton_limits()
    assert len({x.name for x in j})==len(j)
    for x in j:
        assert all(lo<=hi for lo,hi in (x.flexion,x.abduction,x.twist))
        assert clamp_pose(x,(999,-999,999))==(x.flexion[1],x.abduction[0],x.twist[1])
    return len(j)
if __name__=="__main__":
    print(json.dumps({"status":"kinematics_contract_unapproved","joints":validate(),"limits":[asdict(x) for x in skeleton_limits()]},indent=2))
