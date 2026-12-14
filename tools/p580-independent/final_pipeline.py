"""Final candidate validation; never infer passing gates from missing evidence."""
from pathlib import Path
import json
import bpy
from expression_measure import build_targets
from motion import morphs, expression_clips, hair_motion
from assy import inspect
from regression import evaluate
from output import export

def finalize(objects, neutral_views, expression_views, part_indices, hair_specs,
             registered, assy_views, allowed_pairs, audit, out, radius, max_shift, speech_cues=None):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    audit["releaseApproved"]=False
    audit["motion_gate"]=False
    try:
        audit["stage"]="expression_measurement"
        targets=build_targets(objects,neutral_views,expression_views,part_indices,radius,max_shift)
        names=morphs(objects,targets,registered)
        expression_clips(objects,names)
        import math
        deformation={}
        for name in names:
            parts={}
            for part,obj in objects.items():
                keys=obj.data.shape_keys
                if not keys or name not in keys.key_blocks: continue
                basis=keys.key_blocks["Basis"]
                target=keys.key_blocks[name]
                distances=[(v.co-b.co).length for v,b in zip(target.data,basis.data)]
                parts[part]={"vertices":len(distances),"changed":sum(d>1e-7 for d in distances),"max_shift":max(distances,default=0.),"finite":all(math.isfinite(d) for d in distances)}
            deformation[name]={"parts":parts,"passed":bool(parts) and all(v["finite"] for v in parts.values()) and any(v["changed"] for v in parts.values())}
        audit["morph_deformation"]=deformation
        required={"blink","closed","gaze","a","i","u","e","o"}
        audit["morph_deformation_gate"]=required.issubset(deformation) and all(v["passed"] for v in deformation.values())
        audit["hair_motion"]={}
        for name,spec in hair_specs.items():
            audit["hair_motion"][name]=hair_motion(objects[name],spec["roots"],spec["offsets"])
        audit["stage"]="dynamic_collision"
        reports=[]
        for name in names:
            for fraction in (0.,.25,.5,.75,1.):
                for obj in objects.values():
                    keys=obj.data.shape_keys
                    if keys:
                        for key in keys.key_blocks:
                            if key.name!="Basis":
                                key.value=fraction if key.name==name else 0.
                bpy.context.view_layer.update()
                bad=[r for r in inspect(objects,allowed_pairs) if not r["allowed_contact"]]
                reports.append({"expression":name,"fraction":fraction,"intersections":bad})
        for obj in objects.values():
            if obj.data.shape_keys:
                for key in obj.data.shape_keys.key_blocks:
                    if key.name!="Basis":
                        key.value=0.
        bpy.context.view_layer.update()
        audit["expression_checks"]=reports
        audit["expression_collision_gate"]=not any(r["intersections"] for r in reports)
        combined=[]
        for name in names:
            for expression_weight in (0.,.5,1.):
                for sway_weight in (0.,.25,.5,.75,1.):
                    for obj in objects.values():
                        keys=obj.data.shape_keys
                        if keys:
                            for key in keys.key_blocks:
                                if key.name!="Basis":
                                    key.value=sway_weight if key.name=="Sway" else expression_weight if key.name==name else 0.
                    bpy.context.view_layer.update()
                    bad=[r for r in inspect(objects,allowed_pairs) if not r["allowed_contact"]]
                    combined.append({"expression":name,"weight":expression_weight,"sway":sway_weight,"intersections":bad})
        for obj in objects.values():
            if obj.data.shape_keys:
                for key in obj.data.shape_keys.key_blocks:
                    if key.name!="Basis":
                        key.value=0.
        bpy.context.view_layer.update()
        audit["combined_motion_checks"]=combined
        audit["motion_gate"]=audit["morph_deformation_gate"] and bool(combined) and audit["expression_collision_gate"] and not any(r["intersections"] for r in combined)
        from animated_hair_audit import inspect as inspect_animation
        audit["animated_collision"]=inspect_animation(objects["head"],[objects[n] for n in hair_specs],out)
        audit["motion_gate"]=audit["motion_gate"] and audit["animated_collision"]["sampled_pass"]
        if speech_cues:
            from motion import speech_clip
            audit["speech_clip"]=speech_clip(objects,speech_cues,bpy.context.scene.render.fps/bpy.context.scene.render.fps_base)
        audit["speech_sync_verified"]=False
        audit["stage"]="final_reference_comparison"
        scores=evaluate(list(objects.values()),assy_views,out/"difference")
        audit["reference_views"]=scores
        audit["silhouette_gate"]=len(scores)==10 and all(r["iou"]>=.95 for r in scores.values())
        from spatial_audit import inspect_360
        audit["spatial_audit"]=inspect_360(list(objects.values()))
        audit["stage"]="export"
        export(list(objects.values()),out,audit)
    except Exception as exc:
        audit["error"]=str(exc)
        raise
    finally:
        (out/"final_audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")
