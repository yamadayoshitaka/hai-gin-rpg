"""Build image-fit-ready IR for all fine-grained facial regions and hair slots.
No inferred image landmarks are misrepresented as observations.
"""
from facial_micro_parts import regions,validate as validate_face
from hair_parts import slots,validate as validate_hair
from image_mesh_contract import create_part,export_ir,Evidence

def make_micro_parts():
    validate_face();validate_hair()
    out=[]
    for r in regions():
        kind="hair" if r.material_zone=="hair" else "face"
        out.append(create_part("face."+r.id,kind,r.side,"face."+r.parent if r.parent!="neck" else "neck",
                               r.bone,geometry_profile="face_surface" if kind=="face" else "strand_ribbon",
                               evidence=[Evidence(view="front",confidence=0,inferred=True)]))
    for h in slots():
        out.append(create_part("hair."+h.id,"hair",h.side,h.anchor,"head",
                               geometry_profile="strand_ribbon",
                               evidence=[Evidence(view="front",confidence=0,inferred=True)]))
    ir=export_ir(out)
    ir["source"]="unfitted_anatomical_part_template"
    ir["requires_image_analysis"]=True
    ir["requires_real_geometry"]=True
    return ir

if __name__=="__main__":
    import json
    x=make_micro_parts()
    print(json.dumps({"parts":len(x["parts"]),"face_parts":sum(p["id"].startswith("face.") for p in x["parts"]),
                      "hair_parts":sum(p["id"].startswith("hair.") for p in x["parts"]),
                      "geometry_generated":x["geometry_generated"]},indent=2))
