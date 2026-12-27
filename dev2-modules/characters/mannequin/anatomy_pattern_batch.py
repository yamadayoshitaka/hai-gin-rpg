"""Deterministic anatomical mannequin variant batch, image-fit-ready.
Produces per-region IR for multiple body/face/hair variants. No AI image recognition.
No registry promotion. Standard library only.
"""
import argparse,hashlib,json,math,os
from anatomy_parts import make_parts,validate as validate_anatomy
from hair_parts import slots as hair_slots,PRESETS,validate as validate_hair
from image_mesh_contract import create_part,export_ir,Evidence

PROFILES={
 "neutral_female":{"height":1.64,"shoulder":0.93,"hip":1.08,"limb":0.97,"head":1.0},
 "neutral_male":{"height":1.75,"shoulder":1.10,"hip":0.96,"limb":1.04,"head":1.0},
 "slender":{"height":1.72,"shoulder":0.94,"hip":0.94,"limb":1.05,"head":0.98},
 "stocky":{"height":1.65,"shoulder":1.14,"hip":1.10,"limb":0.94,"head":1.03},
 "tall":{"height":1.90,"shoulder":1.02,"hip":1.00,"limb":1.11,"head":0.98},
 "short":{"height":1.52,"shoulder":0.98,"hip":1.01,"limb":0.90,"head":1.02}
}
FACE_PROFILES={
 "neutral":{"eye":1.0,"jaw":1.0,"nose":1.0},
 "wide_eyes":{"eye":1.2,"jaw":1.0,"nose":1.0},
 "narrow_eyes":{"eye":0.84,"jaw":1.0,"nose":1.0},
 "wide_jaw":{"eye":1.0,"jaw":1.18,"nose":1.0},
 "narrow_jaw":{"eye":1.0,"jaw":0.86,"nose":1.0},
 "prominent_nose":{"eye":1.0,"jaw":1.0,"nose":1.2}
}
PART_KIND={"cranium":"face","jaw":"face","chin":"face","nose_bridge":"face","nose_tip":"face",
           "mouth":"face","eye":"face","upper_eyelid":"face","lower_eyelid":"face",
           "eyebrow":"face","ear":"face","nostril":"face","neck":"neck"}
def classify(name):
    base=name.split(".")[0]
    if base in PART_KIND:return PART_KIND[base]
    if base in ("pelvis","abdomen","ribcage"):return "torso"
    if base in ("scapula","clavicle","shoulder","upper_arm","elbow","forearm"):return "arm"
    if base in ("wrist","palm"):return "hand"
    if base.startswith(("thumb_","index_","middle_","ring_","little_")):return "finger"
    if base in ("hip","thigh","knee","shin"):return "leg"
    return "foot"
def dimensions(name,profile,face):
    kind=classify(name);base=name.split(".")[0]
    height=profile["height"]/1.70
    if kind=="face":
        width=face["eye"] if "eye" in base or "eyebrow" in base else face["jaw"] if base in ("jaw","chin") else face["nose"] if base.startswith("nose") else 1.0
        return (width*profile["head"],profile["head"],profile["head"])
    if kind in ("arm","hand","finger"):return (profile["shoulder"],profile["shoulder"],height*profile["limb"])
    if kind in ("leg","foot"):return (profile["hip"],profile["hip"],height*profile["limb"])
    return (profile["shoulder"] if base=="ribcage" else profile["hip"] if base=="pelvis" else 1.0,
            1.0,height)
def make_variant(body="neutral_female",face="neutral",hair="short"):
    validate_anatomy(make_parts());validate_hair()
    if body not in PROFILES or face not in FACE_PROFILES or hair not in PRESETS:
        raise ValueError("unknown variant")
    profile=PROFILES[body];f=FACE_PROFILES[face]
    parts=[]
    for p in make_parts():
        side=p.side if p.side in ("L","R") else "C"
        kind=classify(p.name)
        parts.append(create_part(p.name,kind,side,p.parent or "world",p.bone,
                                 scale=dimensions(p.name,profile,f),
                                 geometry_profile="skinned_surface" if kind not in ("face",) else "face_surface",
                                 evidence=[Evidence(view="front",confidence=0.0,inferred=True)]))
    available={s.id:s for s in hair_slots()}
    for name in PRESETS[hair]:
        slot=available[name]
        side=slot.side
        parts.append(create_part("hair."+name,"hair",side,slot.anchor,"head",
                                 scale=(1,1,1),geometry_profile="strand_ribbon",
                                 evidence=[Evidence(view="front",confidence=0.0,inferred=True)]))
    ir=export_ir(parts)
    ir["variant"]={"body":body,"face":face,"hair":hair}
    ir["source"]="procedural_prior_not_image_observation"
    ir["fit_ready"]=True
    ir["image_recognition_completed"]=False
    ir["pattern_id"]=hashlib.sha256((body+"|"+face+"|"+hair).encode()).hexdigest()[:16]
    return ir

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--out",required=True)
    p.add_argument("--limit",type=int,default=24)
    a=p.parse_args()
    if not 1<=a.limit<=len(PROFILES)*len(FACE_PROFILES)*len(PRESETS):raise ValueError("invalid limit")
    os.makedirs(a.out,exist_ok=True)
    manifest=[]
    for body in PROFILES:
        for face in FACE_PROFILES:
            for hair in PRESETS:
                if len(manifest)>=a.limit:break
                ir=make_variant(body,face,hair)
                name=body+"__"+face+"__"+hair+".json"
                with open(os.path.join(a.out,name),"w") as f:json.dump(ir,f,indent=2)
                manifest.append({"file":name,"pattern_id":ir["pattern_id"],"parts":len(ir["parts"]),"approved":False})
            if len(manifest)>=a.limit:break
        if len(manifest)>=a.limit:break
    with open(os.path.join(a.out,"manifest.json"),"w") as f:json.dump({"count":len(manifest),"total_possible":len(PROFILES)*len(FACE_PROFILES)*len(PRESETS),"items":manifest,"approved":False},f,indent=2)
    print("DEV2_ANATOMY_PATTERN_BATCH",len(manifest),"of",len(PROFILES)*len(FACE_PROFILES)*len(PRESETS))
if __name__=="__main__":main()
