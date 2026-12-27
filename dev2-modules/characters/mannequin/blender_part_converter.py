"""Generic DEV2 mannequin-part conversion: image-fit IR -> Blender mesh modifiers/materials.
Blender-only module. Consumes image_mesh_contract.export_ir output.
Applies to matching named mesh objects; does not pretend to infer geometry from images.
"""
import math
import bpy
from mathutils import Vector

def srgb_to_linear(v):
    v=int(v,16)/255.0
    return v/12.92 if v<=0.04045 else ((v+0.055)/1.055)**2.4

def rgba(hex_color):
    return tuple(srgb_to_linear(hex_color[i:i+2]) for i in (1,3,5))+(1.0,)

def set_material(obj,part):
    name="DEV2_"+part["id"]+"_PBR"
    mat=bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes=True
    p=mat.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value=rgba(part["color_root"])
    p.inputs["Roughness"].default_value=part["roughness"]
    p.inputs["Alpha"].default_value=part["opacity"]
    # Root-to-tip gradient is intentionally not faked without per-strand UVs.
    if obj.data.materials:obj.data.materials[0]=mat
    else:obj.data.materials.append(mat)
    return mat

def apply_part(obj,part):
    if obj.type!="MESH":raise ValueError("target is not a mesh")
    obj.location=tuple(part["anchor"][i]+part["translation"][i] for i in range(3))
    obj.rotation_mode="XYZ"
    obj.rotation_euler=tuple(math.radians(v) for v in part["rotation"])
    obj.scale=tuple(part["scale"])
    set_material(obj,part)
    obj["dev2_part_id"]=part["id"]
    obj["dev2_kind"]=part["kind"]
    obj["dev2_side"]=part["side"]
    obj["dev2_parent_anchor"]=part["parent"]
    obj["dev2_bone"]=part["bone"]
    obj["dev2_curl"]=part["curl"]
    obj["dev2_curvature"]=list(part["curvature"])
    obj["dev2_taper"]=part["taper"]
    obj["dev2_density"]=part["density"]
    obj["dev2_tip_color"]=part["color_tip"]
    obj["dev2_evidence_confidence"]=max((e["confidence"] for e in part["evidence"]),default=0.0)
    obj["dev2_inferred"]=any(e["inferred"] for e in part["evidence"])
    # Parameters stored as custom properties until geometric deformers exist.
    return obj

def apply_ir(ir,objects_by_part,strict=False):
    if ir.get("schema")!="dev2.image_mesh_fit.v1":raise ValueError("unsupported schema")
    report={"applied":[],"missing":[],"deferred_geometry":[],"unapproved":True}
    for part in ir["parts"]:
        obj=objects_by_part.get(part["id"])
        if obj is None:
            report["missing"].append(part["id"])
            continue
        apply_part(obj,part)
        report["applied"].append(part["id"])
        if part["curl"] or any(part["curvature"]) or part["taper"]:
            report["deferred_geometry"].append(part["id"])
    if strict and (report["missing"] or report["deferred_geometry"]):
        raise ValueError("incomplete image-to-geometry conversion: "+str(report))
    return report
