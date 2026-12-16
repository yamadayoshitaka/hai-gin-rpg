"""Offline visual-only HLOD candidates; never replace gameplay collision."""
import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
out.mkdir(parents=True,exist_ok=True)
audit=[]
for level,cell,ratio in ((1,24,.5),(2,96,.18)):
    bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
    groups={}
    image_cache={}
    material_cache={}
    max_texture=1024 if level==1 else 512
    for o in list(bpy.context.scene.objects):
        if o.type!="MESH" or o.animation_data or o.parent or o.modifiers or o.data.shape_keys or o.vertex_groups:continue
        if any(o.get(k) for k in ("damageable","interactive_door","dynamicCollision","guard_section","castle_required_asset")):continue
        n=o.name.lower()
        if any(k in n for k in ("collision","door","stair","rail","water","flame","terrain","floor","interior","furniture")):continue
        if not any(k in n for k in ("roof","facade","exterior","wall","tower","chimney","tree","rock")):continue
        if any(s.link=="OBJECT" or (s.material and getattr(s.material,"surface_render_method","DITHERED")=="BLENDED") for s in o.material_slots):continue
        center=o.matrix_world @ Vector(tuple(sum(v[i] for v in o.bound_box)/8 for i in range(3)))
        key=(math.floor(center.x/cell),math.floor(center.y/cell),math.floor(center.z/cell))
        groups.setdefault(key,[]).append(o)
    for key,objects in sorted(groups.items()):
        if len(objects)<2:continue
        copies=[]
        before=0
        for o in objects:
            o.data.calc_loop_triangles();before+=len(o.data.loop_triangles)
            q=o.copy();q.data=o.data.copy();bpy.context.collection.objects.link(q);copies.append(q)
        bpy.ops.object.select_all(action="DESELECT")
        for q in copies:q.select_set(True)
        bpy.context.view_layer.objects.active=copies[0]
        bpy.ops.object.join()
        q=bpy.context.object;q.name="HLOD_"+str(level)+"_"+"_".join(map(str,key))
        q["visual_only"]=True
        q.data.calc_loop_triangles()
        # Preserve joined geometry and material coverage; simplification is optional.
        original=q.data.copy()
        if before>400:
            m=q.modifiers.new("HLOD reduction","DECIMATE");m.ratio=ratio
            try:
                bpy.ops.object.modifier_apply(modifier=m.name)
            except RuntimeError:
                if q.modifiers.get("HLOD reduction"):q.modifiers.remove(q.modifiers["HLOD reduction"])
        q.data.calc_loop_triangles()
        if not len(q.data.loop_triangles) or not {p.material_index for p in original.polygons}.issubset({p.material_index for p in q.data.polygons}):
            q.data=original
        q.data.calc_loop_triangles()
        for slot in q.material_slots:
            mat=slot.material
            if not mat or not mat.use_nodes:continue
            if mat.name not in material_cache:
                clone=mat.copy()
                for node in clone.node_tree.nodes:
                    if node.type!="TEX_IMAGE" or not node.image:continue
                    im=node.image
                    if im.source!="FILE" or max(im.size)<=max_texture or min(im.size)<=0:continue
                    if im.name not in image_cache:
                        small=im.copy()
                        factor=max_texture/max(im.size)
                        small.scale(max(1,round(im.size[0]*factor)),max(1,round(im.size[1]*factor)))
                        small.pack()
                        image_cache[im.name]=small
                    node.image=image_cache[im.name]
                material_cache[mat.name]=clone
            slot.material=material_cache[mat.name]
        file=q.name+".glb"
        bpy.ops.object.select_all(action="DESELECT")
        q.select_set(True)
        bpy.context.view_layer.objects.active=q
        bpy.ops.export_scene.gltf(filepath=str((out/file).resolve()),export_format="GLB",use_selection=True,export_extras=True)
        if not (out/file).is_file():raise RuntimeError("HLOD export missing: "+file)
        audit.append({"level":level,"cell":key,"file":file,"sources":[o.name for o in objects],"bytes":(out/file).stat().st_size,"before":before,"after":len(q.data.loop_triangles),"visual_only":True,"texture_max":max_texture})
        bpy.data.objects.remove(q,do_unlink=True)
(out/"hlod-manifest.json").write_text(json.dumps({"status":"candidate_only","coordinate_system":"blender_z_up","levels":{"1":{"cell":24,"distance":40},"2":{"cell":96,"distance":150}},"clusters":audit},indent=2))
