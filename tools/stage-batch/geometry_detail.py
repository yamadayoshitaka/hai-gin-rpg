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
    if not any(k in n for k in ("guard","baluster","handrail","atrium_rail","merlon")) and not o.data.shape_keys and len(o.data.polygons)>=4 and min(dims)>.12 and not n.startswith(("wall_","floor_slab","room_floor","wood_stair_step")):
        m=o.modifiers.new("Detail edge bevel","BEVEL")
        soft=any(k in n for k in ("fabric","mattress","pillow","runner","carpet"))
        m.width=min(.12 if soft else .065,min(dims)*(.24 if soft else .12));m.segments=3 if soft else 1;m.harden_normals=False;m.limit_method="ANGLE";m.angle_limit=.55
        # Avoid expensive weighted-normal bake on repeated architecture meshes.
    if any(k in n for k in ("leaf","trunk","rock","barrel","fabric","pillow","mattress","candle")):
        for face in o.data.polygons:face.use_smooth=True
    # Bake modifiers before UV generation so bevel faces receive material coordinates.
    if not o.data.shape_keys and o.modifiers:
        bpy.context.view_layer.objects.active=o
        for mod in list(o.modifiers):
            if mod.name in ("Detail edge bevel","Weighted surface normals"):
                bpy.ops.object.modifier_apply(modifier=mod.name)
    rows.append({"name":o.name,"dimensions":dims,"vertices":len(o.data.vertices),"faces":len(o.data.polygons)})
bpy.ops.wm.save_as_mainfile(filepath=str(p))
(p.parent/"geometry-detail-audit.json").write_text(json.dumps({"status":"review_only","original_match":None,"meshes":rows},indent=2))
