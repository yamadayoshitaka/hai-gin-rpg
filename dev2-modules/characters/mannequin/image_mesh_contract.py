"""Image-driven anatomical mesh fitting contract, shared by hair, face and body.
This is an executable intermediate representation (IR), NOT an image recognizer or GLB generator.
Coordinates are normalized to the reference image; 3D transforms are local to parent anchors.
"""
from dataclasses import dataclass, field, asdict
from typing import Optional
import json, math

PART_TYPES=("hair","face","torso","arm","hand","finger","leg","foot","neck")
SIDES=("L","R","C")
@dataclass
class Evidence:
    view: str
    landmark_ids: list = field(default_factory=list)
    mask_id: Optional[str] = None
    confidence: float = 0.0
    occluded: bool = False
    inferred: bool = False

@dataclass
class MeshPart:
    id: str
    kind: str
    side: str
    parent: str
    bone: str
    anchor: tuple
    translation: tuple = (0.0,0.0,0.0)
    rotation: tuple = (0.0,0.0,0.0)
    scale: tuple = (1.0,1.0,1.0)
    curvature: tuple = (0.0,0.0,0.0)
    curl: float = 0.0
    taper: float = 0.0
    density: float = 1.0
    color_root: str = "#302820"
    color_tip: str = "#302820"
    roughness: float = 0.7
    opacity: float = 1.0
    geometry_profile: str = "surface"
    mirror_partner: Optional[str] = None
    independently_fitted: bool = True
    evidence: list = field(default_factory=list)

def validate(parts):
    names={p.id for p in parts}
    if len(names)!=len(parts):raise ValueError("duplicate ids")
    for p in parts:
        if p.kind not in PART_TYPES or p.side not in SIDES:raise ValueError(p.id+": invalid type/side")
        if not p.parent or not p.bone:raise ValueError(p.id+": missing anchor parent or bone")
        if len(p.anchor)!=3 or len(p.translation)!=3 or len(p.rotation)!=3 or len(p.scale)!=3 or len(p.curvature)!=3:
            raise ValueError(p.id+": invalid vector dimension")
        if any(not math.isfinite(float(v)) for vec in (p.anchor,p.translation,p.rotation,p.scale,p.curvature) for v in vec):
            raise ValueError(p.id+": nonfinite")
        if any(x<=0 for x in p.scale):raise ValueError(p.id+": invalid scale")
        if not 0<=p.curl<=1 or not 0<=p.taper<=1 or not 0<=p.density<=1 or not 0<=p.roughness<=1 or not 0<=p.opacity<=1:
            raise ValueError(p.id+": invalid parameter")
        for color in (p.color_root,p.color_tip):
            if len(color)!=7 or color[0]!="#" or any(c not in "0123456789abcdefABCDEF" for c in color[1:]):
                raise ValueError(p.id+": invalid color")
        if p.mirror_partner and (p.mirror_partner not in names or p.mirror_partner==p.id):
            raise ValueError(p.id+": invalid mirror")
        for e in p.evidence:
            if e.view not in ("front","left","right","back","three_quarter"):
                raise ValueError(p.id+": invalid view")
            if not 0<=e.confidence<=1:raise ValueError(p.id+": confidence")
            if e.occluded and not e.inferred and e.confidence>0.5:
                raise ValueError(p.id+": occluded region cannot be high-confidence observed")
    return True

def create_part(id,kind,side,parent,bone,anchor=(0,0,0),**kwargs):
    return MeshPart(id=id,kind=kind,side=side,parent=parent,bone=bone,anchor=anchor,**kwargs)

def sample():
    return [
        create_part("fringe.L","hair","L","scalp","head",(.08,-.09,1.79),
                    curl=.7,scale=(.7,1,1.4),color_root="#171717",color_tip="#70452e",
                    mirror_partner="fringe.R",geometry_profile="strand_ribbon",
                    evidence=[Evidence(view="front",landmark_ids=["hairline_left"],mask_id="hair_front_left",confidence=.91)]),
        create_part("fringe.R","hair","R","scalp","head",(-.08,-.09,1.79),
                    curl=.2,scale=(1.1,1,.8),color_root="#171717",color_tip="#171717",
                    mirror_partner="fringe.L",geometry_profile="strand_ribbon",
                    evidence=[Evidence(view="front",landmark_ids=["hairline_right"],confidence=.86)]),
        create_part("eye.L","face","L","cranium","head",(.045,-.09,1.76),
                    scale=(1.1,.9,1),geometry_profile="eyeball_lid",
                    evidence=[Evidence(view="front",landmark_ids=["eye_left_outer","eye_left_inner"],confidence=.95)]),
        create_part("upper_arm.L","arm","L","shoulder.L","upper_arm.L",(.26,0,1.5),
                    scale=(1,1,1.05),geometry_profile="skinned_surface",
                    evidence=[Evidence(view="front",landmark_ids=["shoulder_left","elbow_left"],confidence=.88)]),
        create_part("back_hair","hair","C","scalp","head",(0,.09,1.72),
                    geometry_profile="strand_cards",
                    evidence=[Evidence(view="back",confidence=.15,occluded=True,inferred=True)])
    ]

def export_ir(parts):
    validate(parts)
    return {"schema":"dev2.image_mesh_fit.v1","units":"meters","coordinate_system":"Z_up",
            "approval":"unapproved","recognition_executed":False,
            "geometry_generated":False,"parts":[asdict(p) for p in parts]}

if __name__=="__main__":
    print(json.dumps(export_ir(sample()),ensure_ascii=False,indent=2))
