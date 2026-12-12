import bpy,sys,json,math
from pathlib import Path
p=Path(sys.argv[sys.argv.index("--")+1])
bpy.ops.wm.open_mainfile(filepath=str(p))
rows=[]
for o in list(bpy.context.scene.objects):
    if o.type!="MESH":continue
    n=o.name.lower()
    dims=list(o.dimensions)
    if min(dims)<=0:continue
    if any(k in n for k in ("wall","pillar","cornice","trim","lintel","bench","table","shelf","brace","box","band","deck","stone","roof","door","frame")) and not o.data.shape_keys:
        m=o.modifiers.new("Detail edge bevel","BEVEL")
        m.width=min(.035,min(dims)*.08);m.segments=3;m.limit_method="ANGLE";m.angle_limit=.55
        m=o.modifiers.new("Weighted surface normals","WEIGHTED_NORMAL");m.keep_sharp=True
    if any(k in n for k in ("leaf","trunk","rock","barrel")):
        for face in o.data.polygons:face.use_smooth=True
    rows.append({"name":o.name,"dimensions":dims,"vertices":len(o.data.vertices),"faces":len(o.data.polygons)})
bpy.ops.wm.save_as_mainfile(filepath=str(p))
(p.parent/"geometry-detail-audit.json").write_text(json.dumps({"status":"review_only","original_match":None,"meshes":rows},indent=2))
