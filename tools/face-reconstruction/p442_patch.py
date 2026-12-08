from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p417_groom_trial.py");s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b,1)
replace('    p440["refine"](skin,A)','''    p442=runpy.run_path("tools/face-reconstruction/p442_face_detail.py")
    p442["apply"](skin,A)
    p440["refine"](skin,A)''')
replace('    flow=runpy.run_path("tools/face-reconstruction/p441_card_groom.py")','    flow=runpy.run_path("tools/face-reconstruction/p442_card_groom.py")')
replace('    projector.finish(parts,O,A)','''    projector.finish(parts,O,A)
    # Hair before decoration: keep a separate visual checkpoint.
    undecorated=[ob for ob in parts if not ob.name.endswith("_ribbon")]
    p440["render"](scene,O,montage,"hair_without_ribbon",undecorated)
    p442rig=runpy.run_path("tools/face-reconstruction/p442_rig.py")
    p440["render"](scene,O,montage,"hair_pre_rig",parts)
    p440["render"](scene,O,montage,"assembly_pre_rig")
    p442rig["run"](scene,skin,parts,movable,O,A,save)''')
replace('"p441_visual_candidate_INCOMPLETE.blend"','"p442_visual_candidate_INCOMPLETE.blend"')
# Output files use the current revision even though renderer is reused.
r=Path("tools/face-reconstruction/p440_preview.py")
r.write_text(r.read_text().replace('"p440_"+kind','"p442_"+kind'))
replace('A["p441_outputs"]=["p440_face_review.jpg","p440_projected_scalp_review.jpg","p440_hair_only_review.jpg","p440_assembly_review.jpg"]','A["p442_outputs"]=["p442_face_review.jpg","p442_projected_scalp_review.jpg","p442_hair_without_ribbon_review.jpg","p442_hair_only_review.jpg","p442_assembly_review.jpg"]')
p.write_text(s)
for f in (p,r,Path("tools/face-reconstruction/p442_card_groom.py"),Path("tools/face-reconstruction/p442_face_detail.py"),Path("tools/face-reconstruction/p442_rig.py")):py_compile.compile(str(f),doraise=True)
