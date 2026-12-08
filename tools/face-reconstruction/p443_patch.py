from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p417_groom_trial.py");s=p.read_text()
a='    refob=projector.reference(scene,skin,O,A)'
assert s.count(a)==1
s=s.replace(a,'''    single=runpy.run_path("tools/face-reconstruction/p443_single_projection.py")
    single["run"](scene,skin,views,polar,projector,O,A,montage,save)
    return
    refob=projector.reference(scene,skin,O,A)''',1)
p.write_text(s)
for f in (p,Path("tools/face-reconstruction/p443_single_projection.py")):py_compile.compile(str(f),doraise=True)
print("P443 independent six-direction projection review; stop before mesh construction")
