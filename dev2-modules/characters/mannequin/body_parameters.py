"""Parameterized engineering mannequin dimensions; approximate, not clinical anthropometry.
Mass is an input to soft-tissue scale, not a physics-derived mass from mesh volume.
The existing generic rig and retargeting identifiers remain unchanged.
"""
import math

DEFAULTS={"female":(170.0,65.0),"male":(180.0,78.0)}
BUILD={"slim":0.91,"standard":1.0,"muscular":1.09,"large":1.15}

def profile(sex,height_cm=None,mass_kg=None,build_type="standard"):
    if sex not in DEFAULTS:raise ValueError("unsupported sex profile")
    if build_type not in BUILD:raise ValueError("unsupported build type")
    h0,m0=DEFAULTS[sex]
    h=h0 if height_cm is None else float(height_cm)
    m=m0 if mass_kg is None else float(mass_kg)
    if not math.isfinite(h) or not 120<=h<=210:raise ValueError("height_cm outside supported range")
    if not math.isfinite(m) or not 30<=m<=150:raise ValueError("mass_kg outside supported range")
    height_scale=h/h0
    # Scale transverse dimensions relative to height, then adjust approximate tissue bulk.
    relative_bulk=math.sqrt((m/m0)/(height_scale**3))
    tissue=max(0.65,min(1.55,relative_bulk*BUILD[build_type]))
    return {"sex":sex,"height_cm":h,"mass_kg":m,"build_type":build_type,
            "height_scale":height_scale,"soft_tissue_scale":tissue,
            "shoulder_scale":max(0.8,min(1.25,BUILD[build_type])),
            "hip_scale":max(0.8,min(1.25,1+(BUILD[build_type]-1)*0.65)),
            "quality_approved":False}
