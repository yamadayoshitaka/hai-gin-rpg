"""Independent hair-region and strand-group parameter contract for DEV2 mannequin.
No Blender dependency. This defines adjustable slots; it does not generate hair geometry.
"""
from dataclasses import dataclass, asdict
import json

@dataclass(frozen=True)
class HairSlot:
    id: str
    side: str
    anchor: str
    controls: tuple[str,...]
    optional: bool = True

SHAPE=("length","width","thickness","density","root_angle","sweep","curl","wave","taper","strand_count","parting_offset","volume","color","roughness")
def slots():
    result=[]
    def add(name,side="C",anchor="scalp",extra=()):
        result.append(HairSlot(name+("" if side=="C" else "."+side),side,anchor,SHAPE+tuple(extra)))
    add("scalp_cap",extra=("hairline_height","temple_recession","crown_coverage"))
    add("hairline",extra=("widows_peak","forehead_shape"))
    add("part",extra=("direction","position"))
    add("crown",extra=("whorl_direction","lift"))
    add("top_front");add("top_middle");add("top_back")
    add("fringe_center",extra=("eye_clearance",))
    for side in ("L","R"):
        for name in ("fringe_inner","fringe_outer","face_framing_short","face_framing_long",
                     "temple","side_upper","side_middle","side_lower","sideburn",
                     "ear_front","ear_back","back_upper","back_middle","back_lower",
                     "nape","flyaways","baby_hair"):
            add(name,side)
    for name in ("back_center_upper","back_center_middle","back_center_lower","nape_center",
                 "gather_root","ponytail_base","ponytail_mid","ponytail_tip",
                 "bun_core","bun_wrap","braid_root","braid_mid","braid_tip",
                 "ahoge","flyaways_crown"):
        add(name)
    return result

PRESETS={
 "bald":(),
 "buzz":("scalp_cap","hairline"),
 "short":("scalp_cap","hairline","crown","top_front","top_middle","top_back","fringe_center","side_upper.L","side_upper.R","nape_center"),
 "bob":("scalp_cap","hairline","part","crown","fringe_center","side_middle.L","side_middle.R","back_center_middle","nape_center"),
 "long":("scalp_cap","hairline","part","crown","fringe_center","face_framing_long.L","face_framing_long.R","side_lower.L","side_lower.R","back_center_lower","nape_center"),
 "ponytail":("scalp_cap","hairline","crown","gather_root","ponytail_base","ponytail_mid","ponytail_tip"),
 "bun":("scalp_cap","hairline","crown","gather_root","bun_core","bun_wrap"),
 "braid":("scalp_cap","hairline","crown","gather_root","braid_root","braid_mid","braid_tip"),
}
def validate():
    s=slots();ids={x.id for x in s}
    assert len(ids)==len(s)
    for preset,names in PRESETS.items():
        assert set(names)<=ids,(preset,set(names)-ids)
    assert len(s)>=50
    return {"slot_count":len(s),"preset_count":len(PRESETS)}
if __name__=="__main__":
    print(json.dumps({"status":"schema_only","summary":validate(),"slots":[asdict(x) for x in slots()],"presets":PRESETS},ensure_ascii=False,indent=2))
