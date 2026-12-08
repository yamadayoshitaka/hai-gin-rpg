"""Replace only the groom construction section; retain P436 registration
and the existing P433 rendered quality and collision gate."""
from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p417_groom_trial.py")
s=p.read_text()
a=s.index('    # Opposing views of a hollow hairstyle')
b=s.index('    stage("hair_meshes")',a)
assert a<b
s=s[:a]+'''    flow=runpy.run_path("tools/face-reconstruction/p437_flow_groom.py")
    parts,movable,names=flow["build"](scene,head,neutral,views,polar,load,mask,blue,O,A,save)
'''+s[b:]
s=s.replace('"revision":"P423"','"revision":"P437"',1)
assert 'four_horizontal_hair_iou_95' in s and 'sampled_nonzero_sway_clear' in s
p.write_text(s);py_compile.compile(str(p),doraise=True)
py_compile.compile("tools/face-reconstruction/p437_flow_groom.py",doraise=True)
print("P437 direct flow geometry installed; original render and collision gates preserved")
