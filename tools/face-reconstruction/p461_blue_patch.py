"""Replace P457 conservative pruning with actual visible blue attribution."""
from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p457_4k_blender_review.py")
s=p.read_text()
a=s.index('    extra_masks={n:base[n]&~targets[n] for n in ORDER}')
b=s.index('        report.update({"actual_blender_render":True',a)
s=s[:a]+'''    import runpy
    helper=runpy.run_path("tools/face-reconstruction/p461_blue_prune.py")
    original_parts=list(parts)
    backup={o:o.data.copy() for o in parts}
    removed=0;seam_moved=0
    whole=next((o for o in parts if "whole_hair" in o.name),None)
    try:
        removed,removed_objects,diagnostic=helper["prune"](scene,parts,faces,H,original_sources,targets,base,skin_masks,R,W)
        candidate=masks("p461_candidate") if removed else base
        after=stats(candidate)
        def total(x,key,ns=ORDER):return sum(x[n][key] for n in ns)
        noise=lambda x:total(x,"unexpected_skin")
        # Prefer reduced visible blue and protected-skin artifacts. Permit a
        # bounded red increase while refusing a large loss of real hair.
        primary=ORDER[:5]
        blue0=total(before,"extra",primary);blue1=total(after,"extra",primary)
        red0=total(before,"missing",primary);red1=total(after,"missing",primary)
        src=sum(int(targets[n].sum()) for n in primary)
        accepted=bool(removed and blue1<blue0 and noise(after)<=noise(before)
            and red1-red0<=.035*src
            and all(after[n]["missing"]-before[n]["missing"]<=.075*int(targets[n].sum()) for n in primary)
            and sum(after[n]["iou"] for n in primary)>=sum(before[n]["iou"] for n in primary)-.12)
        if not accepted:
            parts[:]=original_parts
            for o,old in backup.items():
                new=o.data;o.data=old
                if new.users==0:bpy.data.meshes.remove(new)
            got=base;selected=before
        else:
            records[:]=[r for r in records if r.get("object") not in removed_objects]
            for o,old in backup.items():
                if old.users==0:bpy.data.meshes.remove(old)
            got=candidate;selected=after
        helper["review"](P/"p461_blue_before_after_review.jpg",targets,base,candidate,got)
        audit={"revision":"P461","actual_4k_masks":True,"candidate_faces_removed":removed,"accepted":accepted,
            "selected_faces_removed":removed if accepted else 0,"before":before,"candidate":after,"selected":selected,
            "totals":{tag:{k:total(vals,k) for k in ("extra","missing","unexpected_skin")} for tag,vals in (("before",before),("candidate",after),("selected",selected))},
            "source_alignment_inferred":True,"isolated_hair_target_occlusion_mismatch_possible":True,
            "releaseApproved":False,**diagnostic}
        (P/"p461_audit.json").write_text(json.dumps(audit,indent=2,allow_nan=False))
        A["p461_blue_removal"]=audit;save()
        print("P461_BLUE_REMOVAL",json.dumps({k:v for k,v in audit.items() if k not in ("affected","ray_attribution")}),flush=True)
'''+s[b:]
p.write_text(s)
py_compile.compile(str(p),doraise=True)
py_compile.compile("tools/face-reconstruction/p461_blue_prune.py",doraise=True)
print("P461 visible blue-ray deletion and measured rollback installed")
