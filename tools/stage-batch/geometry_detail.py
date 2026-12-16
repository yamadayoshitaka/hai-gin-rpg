import bpy,bmesh,sys,json,math
from pathlib import Path
p=Path(sys.argv[sys.argv.index("--")+1])
bpy.ops.wm.open_mainfile(filepath=str(p))
rows=[]
for o in list(bpy.context.scene.objects):
    if o.type!="MESH":continue
    n=o.name.lower()
    dims=list(o.dimensions)
    if min(dims)<=0:continue
    if not o.get("visual_detail") and not o.get("architecture_shell") and not o.get("map_tile") and len(o.data.polygons)<2000 and not any(k in n for k in ("guard","baluster","handrail","atrium_rail","merlon")) and not o.data.shape_keys and len(o.data.polygons)>=4 and min(dims)>.12 and not n.startswith(("wall_","floor_slab","room_floor","wood_stair_step")):
        # Bake bevel directly in mesh space without scene-wide operator evaluation.
        soft=any(k in n for k in ("fabric","mattress","pillow","runner","carpet"))
        width=min(.12 if soft else .065,min(dims)*(.24 if soft else .12))
        if o.data.users>1:o.data=o.data.copy()
        bm=bmesh.new();bm.from_mesh(o.data)
        edges=[e for e in bm.edges if e.is_manifold and e.calc_face_angle(0)>.55]
        if edges:bmesh.ops.bevel(bm,geom=edges,offset=width,segments=3 if soft else 1,affect="EDGES",clamp_overlap=True)
        bm.normal_update();bm.to_mesh(o.data);bm.free();o.data.update()
        # Avoid expensive weighted-normal bake on repeated architecture meshes.
    if not o.get("map_tile") and any(k in n for k in ("leaf","trunk","rock","barrel","fabric","pillow","mattress","candle")):
        for face in o.data.polygons:face.use_smooth=True
    # Bake modifiers before UV generation so bevel faces receive material coordinates.
    if not o.data.shape_keys and o.modifiers:
        bpy.context.view_layer.objects.active=o
        for mod in list(o.modifiers):
            if mod.name in ("Detail edge bevel","Weighted surface normals"):
                bpy.ops.object.modifier_apply(modifier=mod.name)
    o.data.calc_loop_triangles()
    rows.append({"triangles":len(o.data.loop_triangles),"name":o.name,"dimensions":dims,"vertices":len(o.data.vertices),"faces":len(o.data.polygons)})
bpy.ops.wm.save_as_mainfile(filepath=str(p))
(p.parent/"geometry-detail-audit.json").write_text(json.dumps({"status":"review_only","original_match":None,"meshes":rows},indent=2))
