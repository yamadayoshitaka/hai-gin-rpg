"""Fine-grained face and hair topology for image-driven mannequin fitting.
Every region has independent side, deformation controls, and an attachment anchor.
Schema only: does not assert that geometry, texture projection, or image recognition is complete.
"""
from dataclasses import dataclass,asdict
import json

@dataclass(frozen=True)
class Region:
    id:str
    parent:str
    side:str
    bone:str
    controls:tuple
    material_zone:str
    visible:bool=True

COMMON=("width","height","depth","offset_x","offset_y","offset_z","yaw","pitch","roll","curvature","color","roughness")
def regions():
    out=[]
    def add(name,parent,side="C",bone="head",controls=(),material="skin",visible=True):
        id=name if side=="C" else name+"."+side
        out.append(Region(id,parent,side,bone,COMMON+tuple(controls),material,visible))
    for name,parent,controls in [
      ("skull","neck",("cranial_volume",)),
      ("forehead","skull",("slope","hairline_height")),
      ("jaw","skull",("jaw_angle","jaw_open")),
      ("chin","jaw",("projection","cleft")),
      ("nose_root","forehead",("bridge_start",)),
      ("nose_bridge","nose_root",("ridge_height","ridge_curve")),
      ("nose_tip","nose_bridge",("tip_projection","tip_rotation")),
      ("columella","nose_tip",("length",)),
      ("philtrum","nose_tip",("groove_depth",)),
      ("upper_lip","philtrum",("lip_volume","cupid_bow","smile")),
      ("lower_lip","jaw",("lip_volume","smile")),
      ("mouth_corners","jaw",("smile","mouth_width")),
      ("oral_opening","jaw",("open","lip_seal")),
      ("inner_cheek","oral_opening",("depth",)),
      ("upper_gum","oral_opening",("gum_height",)),
      ("lower_gum","oral_opening",("gum_height",)),
      ("upper_teeth","upper_gum",("teeth_spacing","tooth_size")),
      ("lower_teeth","lower_gum",("teeth_spacing","tooth_size")),
      ("tongue_root","oral_opening",("tongue_depth",)),
      ("tongue_body","tongue_root",("tongue_curl","tongue_extension")),
      ("tongue_tip","tongue_body",("tongue_curl",)),
      ("palate","oral_opening",("palate_curve",)),
      ("uvula","palate",("length",)),
      ("throat","oral_opening",("throat_depth",))
    ]:
        add(name,parent,controls=controls,material="oral" if name in ("oral_opening","inner_cheek","upper_gum","lower_gum","tongue_root","tongue_body","tongue_tip","palate","uvula","throat") else "teeth" if "teeth" in name else "skin")
    for side in ("L","R"):
        for name,parent,controls,material in [
          ("temple","skull",("temple_depth",),"skin"),
          ("cheekbone","skull",("prominence",),"skin"),
          ("cheek","cheekbone."+side,("fullness",),"skin"),
          ("nostril","nose_tip",("nostril_open","flare"),"skin"),
          ("nasal_wing","nose_tip",("alar_width","flare"),"skin"),
          ("eye_socket","skull",("socket_depth",),"skin"),
          ("eyeball","eye_socket."+side,("iris_diameter","pupil_diameter","gaze_x","gaze_y"),"eye"),
          ("sclera","eyeball."+side,("sclera_tint",),"eye"),
          ("iris","eyeball."+side,("iris_pattern","iris_diameter"),"iris"),
          ("pupil","iris."+side,("dilation",),"pupil"),
          ("cornea","eyeball."+side,("corneal_bulge",),"cornea"),
          ("upper_eyelid","eye_socket."+side,("blink","lid_crease","lid_thickness"),"skin"),
          ("lower_eyelid","eye_socket."+side,("blink","lid_thickness"),"skin"),
          ("upper_lash","upper_eyelid."+side,("lash_length","lash_density","lash_curl"),"hair"),
          ("lower_lash","lower_eyelid."+side,("lash_length","lash_density","lash_curl"),"hair"),
          ("tear_duct","eye_socket."+side,("duct_size",),"skin"),
          ("eyebrow_inner","forehead",("brow_height","brow_arch","hair_density"),"hair"),
          ("eyebrow_middle","eyebrow_inner."+side,("brow_height","brow_arch","hair_density"),"hair"),
          ("eyebrow_outer","eyebrow_middle."+side,("brow_height","brow_arch","hair_density"),"hair"),
          ("ear_helix","skull",("ear_angle","helix_roll"),"skin"),
          ("ear_antihelix","ear_helix."+side,("fold_depth",),"skin"),
          ("ear_concha","ear_helix."+side,("concha_depth",),"skin"),
          ("ear_tragus","ear_concha."+side,("tragus_size",),"skin"),
          ("ear_antitragus","ear_concha."+side,("antitragus_size",),"skin"),
          ("ear_lobe","ear_helix."+side,("lobe_size","lobe_attachment"),"skin"),
          ("ear_canal","ear_concha."+side,("canal_depth",),"skin")
        ]:
            add(name,parent,side,controls=controls,material=material)
    return out

def validate():
    items=regions()
    names={p.id for p in items}
    if len(names)!=len(items):raise ValueError("duplicate region")
    for p in items:
        if p.side not in ("C","L","R") or not p.controls:raise ValueError(p.id)
        if p.parent not in names and p.parent not in ("neck",):raise ValueError("missing parent "+p.id+" -> "+p.parent)
    for p in items:
        seen=set();cur=p
        while cur.parent in names:
            if cur.id in seen:raise ValueError("cycle "+cur.id)
            seen.add(cur.id)
            cur=next(q for q in items if q.id==cur.parent)
    return {"count":len(items),"oral":len([p for p in items if p.material_zone=="oral"]),"eyes":len([p for p in items if "eye" in p.id or "iris" in p.id or "pupil" in p.id]),"ears":len([p for p in items if p.id.startswith("ear_")])}
if __name__=="__main__":
    print(json.dumps({"status":"schema_only","summary":validate(),"regions":[asdict(x) for x in regions()]},indent=2))
