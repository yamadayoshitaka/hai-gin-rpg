"""Integrate anatomy and hair stages using measurements derived from source images."""
from pathlib import Path
import json
import bpy
from parts import build_parts, join_head_neck
from hair_measure import reconstruct_bundle
from texture import bake
from assy import assemble
from output import reviews
from regression import evaluate
import numpy as np

def union_references(head, neck):
    refs={}
    for h in head:
        for n in neck:
            if h.get("id")!=n.get("id") or h["mask"].shape!=n["mask"].shape:
                continue
            if not np.allclose(h["projection"],n["projection"],rtol=0,atol=1e-8):
                continue
            refs[str(len(refs))]=dict(h,mask=np.maximum(h["mask"],n["mask"]))
    if len(refs)<2:
        raise ValueError("Missing paired head-neck source masks")
    return refs

def part_quality(objects, measurements, out, names):
    reports={}
    for name in names:
        views=measurements[name]["views"]
        if len(views)<2:
            raise ValueError("Insufficient part references: "+name)
        reports[name]=evaluate([objects[name]],{str(i):v for i,v in enumerate(views)},out/name)
    return reports

def passes_parts(reports):
    return bool(reports) and all(bool(v) and all(.95<=s["iou"]<=1. for s in v.values()) for v in reports.values())

def reconstruct_assembly(measurements, bundles, texture_views, allowed_pairs, out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    audit={"releaseApproved":False,"stage":"anatomy"}
    try:
        objects=build_parts(measurements)
        from local_shape import correct, source_regress
        from parts import weld_and_check
        audit["local_correction"]={}
        for name,obj in objects.items():
            audit["local_correction"][name]=correct(obj,measurements[name]["views"])
        audit["part_regression"]={name:source_regress(obj,measurements[name]["views"],out/"part_regression"/name) for name,obj in objects.items()}
        audit["parts_before_assembly"]=part_quality(objects,measurements,out/"parts_before",list(objects))
        union_views=union_references(measurements["head"]["views"],measurements["neck"]["views"])
        audit["neck_before_union"]=evaluate([objects["head"],objects["neck"]],union_views,out/"neck_before")
        audit["neck"]=join_head_neck(objects["head"],objects.pop("neck"))
        texture_views["head"]=texture_views["head"]+texture_views["neck"]
        audit["topology"]={name:weld_and_check(obj) for name,obj in objects.items()}
        audit["neck_regression"]=source_regress(objects["head"],list(union_views.values()),out/"neck_regression")
        audit["neck_topology"]=weld_and_check(objects["head"])
        audit["neck_after_union"]=evaluate([objects["head"]],union_views,out/"neck_after")
        audit["neck_gate"]=passes_parts({"union":audit["neck_after_union"]}) and audit["neck_topology"]["nonmanifold_edges"]==0
        audit["stage"]="hair"
        movable={}
        audit["hair"]={}
        audit["hair_regression"]={}
        if not bundles:
            raise ValueError("No measured hair bundles")
        for name,spec in bundles.items():
            if name in objects:
                raise ValueError("Duplicate part: "+name)
            obj,report=reconstruct_bundle(name,spec["views"],spec["thickness"])
            objects[name]=obj
            movable[name]=report["movable_indices"]
            audit["hair"][name]=report
            audit["hair_regression"][name]=source_regress(obj,spec["views"],out/"hair_regression"/name,protected=tuple(report["fixed_roots"]))
        audit["stage"]="assembly"
        audit["assembly"]=assemble(objects,list(bundles),movable,allowed_pairs)
        audit["intersection_gate"]=audit["assembly"]["intersection_gate"]
        names=[n for n in measurements if n not in ("head","neck")]
        audit["parts_after_assembly"]=part_quality(objects,measurements,out/"parts_after",names)
        audit["face_parts_gate"]=audit["neck_gate"] and passes_parts(audit["parts_before_assembly"]) and passes_parts(audit["parts_after_assembly"])
        audit["hair_after_assembly"]={name:evaluate([objects[name]],{str(i):v for i,v in enumerate(spec["views"])},out/"hair_after"/name) for name,spec in bundles.items()}
        audit["hair_parts_gate"]=passes_parts(audit["hair_after_assembly"])
        audit["stage"]="texture"
        audit["texture"]={}
        for name,obj in objects.items():
            if name not in texture_views:
                raise ValueError("Missing source texture views: "+name)
            audit["texture"][name]=bake(obj,texture_views[name],unlit=name in bundles)
        audit["texture_gate"]=all(r["coverage"]>=.95 for r in audit["texture"].values())
        audit["stage"]="assembly_review"
        bpy.ops.wm.save_as_mainfile(filepath=str((out/"assembly_candidate.blend").resolve()))
        reviews(list(objects.values()),out/"review")
        return objects,audit
    except Exception as exc:
        audit["error"]=str(exc)
        raise
    finally:
        (out/"assembly_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
