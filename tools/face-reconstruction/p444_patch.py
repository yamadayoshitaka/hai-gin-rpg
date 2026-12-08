from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p417_groom_trial.py");s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
replace('    projection=runpy.run_path("tools/face-reconstruction/p441_projection.py")','    projection=runpy.run_path("tools/face-reconstruction/p444_projector.py")')
replace('    return\n    refob=projector.reference(scene,skin,O,A)\n    p440["render"](scene,O,montage,"projected_scalp",[refob])\n    refob.hide_render=True;refob.hide_set(True)','''    checks=runpy.run_path("tools/face-reconstruction/p444_review_tests.py")
    checks["face"](scene,skin,O,A,montage,save)''')
replace('    flow=runpy.run_path("tools/face-reconstruction/p442_card_groom.py")','    flow=runpy.run_path("tools/face-reconstruction/p444_groom.py")')
replace('    p442rig=runpy.run_path("tools/face-reconstruction/p442_rig.py")','    p442rig=runpy.run_path("tools/face-reconstruction/p444_rig.py")')
replace('    p442rig["run"](scene,skin,parts,movable,O,A,save)','''    rig,chains,amp,baseline,trials=p442rig["run"](scene,skin,parts,movable,O,A,save)
    checks["motion"](scene,skin,parts,rig,chains,amp,baseline,trials,O,A,montage,save)''')
replace('"p442_visual_candidate_INCOMPLETE.blend"','"p444_visual_candidate_INCOMPLETE.blend"')
r=Path("tools/face-reconstruction/p440_preview.py");r.write_text(r.read_text().replace('"p442_"+kind','"p444_"+kind'))
p.write_text(s)
for f in (p,r,*[Path("tools/face-reconstruction/p444_"+n+".py") for n in ("projector","groom","rig","review_tests")]):py_compile.compile(str(f),doraise=True)
print("P444 full pipeline installed, visual defect tests and motion collision sample tests; no release")
