import bpy,sys,json
from pathlib import Path
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
out.mkdir(parents=True,exist_ok=True)
rows=[]
scene_totals={}
for level,ratio in ((1,.55),(2,.25)):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
    def triangle_total():
        total=0
        for obj in bpy.context.scene.objects:
            if obj.type=="MESH":
                obj.data.calc_loop_triangles();total+=len(obj.data.loop_triangles)
        return total
    scene_before=triangle_total()
    # Drop only explicitly marked visual-only terrain accents in far LOD.
    if level==2:
        for obj in list(bpy.context.scene.objects):
            if obj.type=="MESH" and obj.get("visual_only") and obj.get("lod_detail") and obj.name.startswith("terrain_detail_") and not obj.get("damageable") and not obj.get("dynamicCollision"):
                obj.data.calc_loop_triangles()
                rows.append({"level":level,"mesh":obj.name,"before":len(obj.data.loop_triangles),"after":0,"removed_visual_detail":True})
                bpy.data.objects.remove(obj,do_unlink=True)
    simplified_cache={}
    # Keep source datablocks alive while reusing identical static mesh results.
    source_meshes={o.data.as_pointer():o.data for o in bpy.context.scene.objects if o.type=="MESH" and o.data.users>1}
    for o in bpy.context.scene.objects:
        if o.type!="MESH" or o.data.shape_keys or o.animation_data or o.get("guard_section") or o.get("interactive_door") or o.get("dynamicCollision") or o.get("castle_required_asset"):continue
        o.data.calc_loop_triangles()
        before=len(o.data.loop_triangles)
        if before<400:continue
        if o.modifiers or o.vertex_groups or any(s.link=="OBJECT" for s in o.material_slots):continue
        # Keep source mesh sharing intact when no simplification is possible.
        if o.get("architecture_shell") or o.get("map_tile") or o.get("damageable"):continue
        if any(k in o.name.lower() for k in ("stair","floor","wall","collision","rail","door","terrain_merged")):continue
        source_key=o.data.as_pointer()
        if source_key in simplified_cache:
            o.data=simplified_cache[source_key]
            rows.append({"level":level,"mesh":o.name,"before":before,"after":len(o.data.loop_triangles),"reused":True})
            continue
        shared=source_key in source_meshes
        if shared:o.data=o.data.copy()
        original=source_meshes[source_key] if shared else o.data.copy()
        bpy.context.view_layer.objects.active=o
        m=o.modifiers.new("Distant LOD","DECIMATE");m.ratio=ratio
        m.use_collapse_triangulate=True
        try:
            bpy.ops.object.modifier_apply(modifier=m.name)
        except RuntimeError as exc:
            if o.modifiers.get("Distant LOD"):o.modifiers.remove(o.modifiers["Distant LOD"])
            discarded=o.data;o.data=original
            if discarded.users==0:bpy.data.meshes.remove(discarded)
            rows.append({"level":level,"mesh":o.name,"before":before,"after":before,"error":str(exc)})
            continue
        o.data.calc_loop_triangles()
        after=len(o.data.loop_triangles)
        original.calc_loop_triangles()
        used_materials={p.material_index for p in original.polygons}
        remaining_materials={p.material_index for p in o.data.polygons}
        if after>=before or after==0 or not used_materials.issubset(remaining_materials):
            discarded=o.data;o.data=original
            if discarded.users==0:bpy.data.meshes.remove(discarded)
            after=before
        elif not shared and original.users==0:bpy.data.meshes.remove(original)
        if shared and after<before:simplified_cache[source_key]=o.data
        rows.append({"level":level,"mesh":o.name,"before":before,"after":after})
    scene_after=triangle_total()
    unique_meshes={o.data.as_pointer():o.data for o in bpy.context.scene.objects if o.type=="MESH"}
    unique_triangles=sum(len(m.loop_triangles) for m in unique_meshes.values())
    scene_totals[str(level)]={"before":scene_before,"after":scene_after,"reduction":1-scene_after/max(1,scene_before),"unique_meshes":len(unique_meshes),"unique_triangles":unique_triangles,"reused_instances":sum(1 for r in rows if r["level"]==level and r.get("reused"))}
    bpy.ops.export_scene.gltf(filepath=str((out/f"lod-{level}.glb").resolve()),export_format="GLB",export_extras=True,export_lights=True,export_image_format="JPEG",export_jpeg_quality=85)
    (out/"lod-audit.json").write_text(json.dumps(rows,indent=2))
    totals={str(k):{"before":sum(r["before"] for r in rows if r["level"]==k),"after":sum(r["after"] for r in rows if r["level"]==k)} for k in (1,2)}
    (out/"lod-reduction-summary.json").write_text(json.dumps({"modified_meshes":totals,"whole_scene":scene_totals},indent=2))
