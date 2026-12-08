from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p417_groom_trial.py");s=p.read_text()
def replace(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b,1)
replace("    # Re-measure the actual post-face mesh at the neutral frame.",'''    p439=runpy.run_path("tools/face-reconstruction/p439_surface_regression.py")
    p439["face"](scene,skin,O,A,montage,save)
    # Re-measure the actual post-face mesh at the neutral frame.''')
replace('    stage("hair_meshes")','''    p439["hair"](parts,head,neutral,views,A,save)
    stage("hair_meshes")''')
replace('"revision":"P438"','"revision":"P439"')
p.write_text(s)
for f in (p,Path("tools/face-reconstruction/p439_surface_regression.py")):py_compile.compile(str(f),doraise=True)
print("P439 protected shape-key-aware face relaxation and continuous groom regression installed")
