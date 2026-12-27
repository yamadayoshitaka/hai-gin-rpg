"""Anatomical region decomposition and independent deformation parameters.
Prototype contract: no claim of medical precision or watertight skin.
Run: python3 anatomy_parts.py (no Blender required).
"""
from dataclasses import dataclass, asdict
import json

@dataclass(frozen=True)
class Part:
    name: str
    parent: str | None
    side: str
    controls: tuple[str,...]
    bone: str
    surface: str = "skin"

def make_parts():
    parts=[Part("pelvis",None,"center",("width","depth","tilt"),"pelvis"),
           Part("abdomen","pelvis","center",("waist_width","depth","length"),"spine"),
           Part("ribcage","abdomen","center",("chest_width","depth","length"),"chest"),
           Part("neck","ribcage","center",("circumference","length","tilt"),"neck"),
           Part("cranium","neck","center",("width","height","depth"),"head"),
           Part("jaw","cranium","center",("width","length","angle"),"head"),
           Part("chin","jaw","center",("width","projection","height"),"head"),
           Part("nose_bridge","cranium","center",("width","height","projection"),"head"),
           Part("nose_tip","nose_bridge","center",("width","projection"),"head"),
           Part("mouth","jaw","center",("width","lip_upper","lip_lower","corner_angle"),"head")]
    for side in ("L","R"):
        for name,parent,bone,controls in [
          ("scapula","ribcage","clavicle",("width","rotation")),
          ("clavicle","ribcage","clavicle",("length","angle")),
          ("shoulder","clavicle","upper_arm",("width","volume")),
          ("upper_arm","shoulder","upper_arm",("length","circumference")),
          ("elbow","upper_arm","forearm",("width","bend")),
          ("forearm","elbow","forearm",("length","circumference","twist")),
          ("wrist","forearm","hand",("width","depth")),
          ("palm","wrist","hand",("width","length","thickness")),
          ("hip","pelvis","thigh",("width","volume")),
          ("thigh","hip","thigh",("length","circumference")),
          ("knee","thigh","shin",("width","bend")),
          ("shin","knee","shin",("length","circumference")),
          ("ankle","shin","foot",("width","depth")),
          ("heel","ankle","foot",("width","length")),
          ("forefoot","ankle","foot",("width","length"))]:
            parts.append(Part(name+"."+side,parent+("."+side if parent not in ("ribcage","pelvis") else ""),side,controls,bone+"."+side))
        for finger in ("thumb","index","middle","ring","little"):
            parent="palm."+side
            for seg in ("proximal","middle","distal"):
                n=finger+"_"+seg+"."+side
                parts.append(Part(n,parent,side,("length","width","curl"),"finger"+str(("thumb","index","middle","ring","little").index(finger)+1)+"."+side))
                parent=n
        for name,parent,controls in [
          ("eye","cranium",("width","height","spacing","cant","depth")),
          ("upper_eyelid","eye."+side,("thickness","curve","blink")),
          ("lower_eyelid","eye."+side,("thickness","curve","blink")),
          ("eyebrow","cranium",("width","thickness","arch","angle")),
          ("ear","cranium",("width","height","rotation")),
          ("nostril","nose_tip",("width","opening"))]:
            parts.append(Part(name+"."+side,parent,side,controls,"head"))
    return parts

def validate(parts):
    names={p.name for p in parts}
    assert len(names)==len(parts)
    assert all(p.parent is None or p.parent in names for p in parts)
    assert all(p.controls for p in parts)
    assert all(p.bone for p in parts)
    for p in parts:
        seen=set()
        current=p
        while current.parent:
            assert current.name not in seen,"parent cycle"
            seen.add(current.name)
            current=next(q for q in parts if q.name==current.parent)
    return True

if __name__=="__main__":
    parts=make_parts()
    validate(parts)
    print(json.dumps({"status":"anatomical_parts_schema_only","count":len(parts),"parts":[asdict(p) for p in parts]},indent=2))
