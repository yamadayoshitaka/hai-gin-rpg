"""Fine, bounded anatomical face fields over the original connected quad cage.

These are regeneration controls in millimeters (scaled to measured IPD).
No topology mutation, identity reference or destructive vertex replacement.
Existing directional morphs compose through the same deformation function.
"""
import numpy as np
import math

# x is lateral, y anterior is negative, z superior.
FIELDS={
 "nose_bridge_projection":("bridge",(0,-1,0),(.26,.33,.45)),
 "nose_bridge_width":("bridge","width",(.36,.32,.44)),
 "nose_tip_projection":("tip",(0,-1,0),(.25,.25,.23)),
 "nose_tip_height":("tip",(0,0,1),(.23,.27,.25)),
 "nose_ala_L_width":("ala_L",(1,0,0),(.23,.32,.22)),
 "nose_ala_R_width":("ala_R",(-1,0,0),(.23,.32,.22)),
 "nose_ala_L_depth":("ala_L",(0,-1,0),(.24,.24,.23)),
 "nose_ala_R_depth":("ala_R",(0,-1,0),(.24,.24,.23)),
 "upper_lip_projection":("upper_lip",(0,-1,0),(.42,.25,.13)),
 "lower_lip_projection":("lower_lip",(0,-1,0),(.42,.25,.14)),
 "upper_lip_peak_L":("lip_peak_L",(0,0,1),(.13,.23,.14)),
 "upper_lip_peak_R":("lip_peak_R",(0,0,1),(.13,.23,.14)),
 "mouth_corner_L_height":("corner_L",(0,0,1),(.22,.28,.20)),
 "mouth_corner_R_height":("corner_R",(0,0,1),(.22,.28,.20)),
 "mouth_corner_L_width":("corner_L",(1,0,0),(.22,.28,.20)),
 "mouth_corner_R_width":("corner_R",(-1,0,0),(.22,.28,.20)),
 "philtrum_projection":("philtrum",(0,-1,0),(.20,.24,.16)),
 "cheek_L_volume":("cheek_L",(0,-1,0),(.44,.55,.40)),
 "cheek_R_volume":("cheek_R",(0,-1,0),(.44,.55,.40)),
 "jaw_L_width":("jaw_L",(1,0,0),(.44,.61,.40)),
 "jaw_R_width":("jaw_R",(-1,0,0),(.44,.61,.40)),
 "chin_projection":("chin",(0,-1,0),(.43,.39,.31)),
 "chin_height":("chin",(0,0,1),(.42,.39,.30)),
 "brow_L_ridge":("brow_L",(0,-1,0),(.34,.27,.22)),
 "brow_R_ridge":("brow_R",(0,-1,0),(.34,.27,.22)),
}
SCHEMA={k:{"min_mm":-2.0,"max_mm":2.0,"default_mm":0.0,"step_mm":.05,
           "anchor":a,"support_ipd":list(r),"regenerate":True}
        for k,(a,d,r) in FIELDS.items()}

def validate(cfg):
    if set(cfg)-set(SCHEMA):raise ValueError("unknown face micro field")
    out={}
    for k in SCHEMA:
        val=float(cfg.get(k,0.))
        if not math.isfinite(val) or not -2<=val<=2:raise ValueError("face micro "+k)
        out[k]=val
    return out

def anchors(skin,eye_centers,mouth_center):
    skin=np.asarray(skin,dtype=float);eyes=np.asarray(eye_centers,dtype=float)
    mid=eyes.mean(0);unit=float(np.linalg.norm(eyes[0]-eyes[1]))
    if not .035<unit<.085:raise ValueError("face micro IPD")
    mouth=np.asarray(mouth_center,dtype=float)
    # Each anchor chooses an actual anterior skin vertex near an anatomical
    # search box measured relative to the eye/mouth anchors, never a photo.
    def locate(x,z,rx,rz):
        idx=np.flatnonzero((abs(skin[:,0]-x)<unit*rx)&(abs(skin[:,2]-z)<unit*rz))
        if not len(idx):raise ValueError("missing anatomical skin region")
        # Favor actual anterior surface but avoid selecting the farthest edge
        # of the local box; preserves stable, anatomically grounded locations.
        score=skin[idx,1]+.25*abs(skin[idx,0]-x)+.25*abs(skin[idx,2]-z)
        return skin[idx[int(np.argmin(score))]].copy()
    def eye_loc(sign):return eyes[np.argmax(sign*eyes[:,0])]
    found={}
    found["bridge"]=locate(mid[0],mid[2]-.10*unit,.12,.15)
    found["tip"]=locate(mid[0],mid[2]-.56*unit,.14,.20)
    for label,sign in (("L",1),("R",-1)):
        found["ala_"+label]=locate(mid[0]+sign*.18*unit,found["tip"][2]-.10*unit,.12,.16)
        found["lip_peak_"+label]=locate(mouth[0]+sign*.12*unit,mouth[2]+.085*unit,.10,.09)
        found["corner_"+label]=locate(mouth[0]+sign*.31*unit,mouth[2],.12,.13)
        found["cheek_"+label]=locate(mid[0]+sign*.69*unit,mid[2]-.47*unit,.18,.20)
        found["jaw_"+label]=locate(mid[0]+sign*.68*unit,mouth[2]-.33*unit,.16,.22)
        e=eye_loc(sign)
        found["brow_"+label]=locate(e[0],e[2]+.28*unit,.19,.16)
    found["upper_lip"]=locate(mouth[0],mouth[2]+.09*unit,.16,.105)
    found["lower_lip"]=locate(mouth[0],mouth[2]-.10*unit,.16,.105)
    found["philtrum"]=locate(mouth[0],mouth[2]+.23*unit,.10,.10)
    found["chin"]=locate(mouth[0],mouth[2]-.43*unit,.16,.20)
    return {"ipd":unit,"positions":found}

def deform(points,frame,config):
    cfg=validate(config);src=np.asarray(points,dtype=float);out=src.copy()
    unit=frame["ipd"]
    if not np.isfinite(src).all():raise ValueError("nonfinite face points")
    for k,(anchor,direction,radii) in FIELDS.items():
        amount=cfg[k]*.001*unit/.063
        if not amount:continue
        center=frame["positions"][anchor]
        local=(src-center)/(np.asarray(radii)*unit)
        weight=np.clip(1.-np.sum(local*local,axis=1),0,1)**2
        if direction=="width":
            out[:,0]+=amount*np.clip((src[:,0]-center[0])/(unit*.13),-1,1)*weight
        else:
            out+=np.asarray(direction)*amount*weight[:,None]
    return out

def audit(before,after,faces):
    """Triangulated orientation/area audit; no topology changes permitted."""
    before=np.asarray(before);after=np.asarray(after)
    if before.shape!=after.shape or not np.isfinite(after).all():raise ValueError("face micro shape")
    tris=np.asarray([(f[0],f[i],f[i+1]) for f in faces for i in range(1,len(f)-1)],dtype=int)
    def cross(p):
        x=p[tris];return np.cross(x[:,1]-x[:,0],x[:,2]-x[:,0])
    a,b=cross(before),cross(after)
    mag=np.linalg.norm(a,axis=1);active=mag>1.e-11
    ratio=float(np.min(np.linalg.norm(b[active],axis=1)/mag[active]))
    reversed_count=int(np.count_nonzero(np.sum(a[active]*b[active],axis=1)<0))
    if reversed_count or ratio<=.25:raise ValueError(f"face micro inverted/near-collapse: {reversed_count}, {ratio}")
    return {"reversed_triangles":reversed_count,"min_area_ratio":ratio,
            "max_displacement_m":float(np.linalg.norm(after-before,axis=1).max()),"controls":len(SCHEMA)}
