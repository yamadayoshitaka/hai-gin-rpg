import bpy,sys,json
from pathlib import Path
from mathutils import Vector
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
rows=[]
for o in bpy.context.scene.objects:
    if o.type!="MESH":continue
    pts=[o.matrix_world@Vector(v) for v in o.bound_box]
    lo=[min(v[i] for v in pts) for i in range(3)]
    hi=[max(v[i] for v in pts) for i in range(3)]
    rows.append(dict(id=o.name,lo=lo,hi=hi,material=o.name.split("_")[0],supports=[]))
for a in rows:
    if a["lo"][2]<.1:continue
    for b in rows:
        if a is b or b["lo"][2]>=a["lo"][2]-.05:continue
        if abs(b["hi"][2]-a["lo"][2])>.25:continue
        if all(min(a["hi"][i],b["hi"][i])-max(a["lo"][i],b["lo"][i])>.03 for i in (0,1)):
            a["supports"].append(b["id"])
(out/"support-graph.json").write_text(json.dumps({"method":"bounding-box contact candidates","objects":rows},indent=2))
