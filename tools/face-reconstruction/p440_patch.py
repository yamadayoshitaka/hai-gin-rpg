from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p417_groom_trial.py");s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b,1)
replace('    # Re-measure the actual post-face mesh at the neutral frame.','''    p440=runpy.run_path("tools/face-reconstruction/p440_preview.py")
    p440["refine"](skin,A)
    # Re-measure the actual post-face mesh at the neutral frame.''')
replace('    flow=runpy.run_path("tools/face-reconstruction/p437_flow_groom.py")','''    p440["render"](scene,O,montage,"face")
    p440["reference_planes"](scene,views,O)
    flow=runpy.run_path("tools/face-reconstruction/p440_curve_groom.py")''')
replace('    p439["hair"](parts,head,neutral,views,A,save)','''    p440["render"](scene,O,montage,"hair_only",parts)
    A["status"]="visual_review_only"
    A["releaseApproved"]=False
    A["quality_pass"]=False
    A["p440_outputs"]=["p440_face_review.jpg","p440_hair_only_review.jpg"]
    A["p440_motion_and_release_tests"]="not_run_in_visual_review"
    save()
    bpy.ops.wm.save_as_mainfile(filepath=str((O/"p440_visual_candidate_INCOMPLETE.blend").resolve()),copy=True,compress=True)
    return''')
for f in (p,Path("tools/face-reconstruction/p440_curve_groom.py"),Path("tools/face-reconstruction/p440_preview.py")):
    if f==p:f.write_text(s)
    py_compile.compile(str(f),doraise=True)
print("P440 actual Blender visual review; no release acceptance")
