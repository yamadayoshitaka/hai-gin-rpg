"""Blender-native output; preserve animated topology and never publish failed candidates."""
import bpy
import json
import hashlib
from pathlib import Path
from mathutils import Vector

def optimize(objects):
    # Exact duplicate material slots only; no geometry decimation or morph changes.
    report={}
    for obj in objects:
        if obj.type!="MESH":
            continue
        slots=obj.data.materials
        before=len(slots)
        for i in range(len(slots)-1,-1,-1):
            first=next((j for j in range(i) if slots[j]==slots[i]),None)
            if first is None:
                continue
            for poly in obj.data.polygons:
                if poly.material_index==i:
                    poly.material_index=first
            slots.pop(index=i)
        report[obj.name]={"vertices":len(obj.data.vertices),"materials_before":before,"materials_after":len(slots)}
    return report

def reviews(objects,out):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    scene=bpy.context.scene
    points=[o.matrix_world@Vector(c) for o in objects for c in o.bound_box]
    if not points:
        raise ValueError("No review geometry")
    lo=Vector(tuple(min(p[i] for p in points) for i in range(3)))
    hi=Vector(tuple(max(p[i] for p in points) for i in range(3)))
    center=(lo+hi)/2
    extent=(hi-lo).length
    if extent<=0:
        raise ValueError("Degenerate review bounds")
    data=bpy.data.cameras.new("P580_review")
    camera=bpy.data.objects.new("P580_review",data)
    scene.collection.objects.link(camera)
    previous=scene.camera
    settings=(scene.render.filepath,scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage,scene.render.image_settings.file_format)
    directions={"front":(0,-1,0),"back":(0,1,0),"left":(-1,0,0),"right":(1,0,0),"top":(0,0,1),"bottom":(0,0,-1),"front_left":(-1,-1,0),"front_right":(1,-1,0),"back_left":(-1,1,0),"back_right":(1,1,0)}
    try:
        scene.camera=camera
        data.type="ORTHO"
        data.ortho_scale=extent*1.1
        scene.render.resolution_x=2048
        scene.render.resolution_y=2048
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="JPEG"
        for name,direction in directions.items():
            camera.location=center+Vector(direction).normalized()*extent*3
            camera.rotation_euler=(center-camera.location).to_track_quat("-Z","Y").to_euler()
            scene.render.filepath=str(out/(name+".jpg"))
            bpy.ops.render.render(write_still=True)
    finally:
        scene.camera=previous
        scene.render.filepath,scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage,scene.render.image_settings.file_format=settings
        bpy.data.objects.remove(camera,do_unlink=True)
        bpy.data.cameras.remove(data)

def export(objects,out,audit):
    out=Path(out)
    out.mkdir(parents=True,exist_ok=True)
    audit["releaseApproved"]=False
    try:
        audit["optimization"]=optimize(objects)
        reviews(objects,out/"review")
        bpy.ops.wm.save_as_mainfile(filepath=str((out/"candidate.blend").resolve()))
        required=("source_gate","silhouette_gate","intersection_gate","motion_gate","texture_gate","local_shape_gate","face_parts_gate","hair_parts_gate")
        audit["failed_candidate_gates"]=[k for k in required if audit.get(k) is not True]
        audit["review_only"]=True
        bpy.ops.object.select_all(action="DESELECT")
        for obj in objects:
            obj.select_set(True)
        target=out/"review_candidate.glb"
        options=dict(filepath=str(target.resolve()),export_format="GLB",use_selection=True,export_animations=True)
        # Preserve morph topology and texture quality; use lossless structural options only.
        supported=bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
        for name,value in {"export_unused_images":False,"export_unused_textures":False,"export_extras":False,"export_cameras":False,"export_lights":False,"export_morph":True,"export_morph_normal":True}.items():
            if name in supported: options[name]=value
        audit["export_options"]={k:v for k,v in options.items() if k!="filepath"}
        bpy.ops.export_scene.gltf(**options)
        audit["glb_sha256"]=hashlib.sha256(target.read_bytes()).hexdigest()
        audit["candidate_exported"]=True
        audit["review_glb"]=target.name
        before=set(bpy.data.objects)
        def signature(o):
            keys=o.data.shape_keys
            coords=[o.matrix_world@v.co for v in o.data.vertices]
            bounds=[[min(v[i] for v in coords),max(v[i] for v in coords)] for i in range(3)] if coords else []
            return {"morphs":sorted(k.name for k in keys.key_blocks if k.name!="Basis") if keys else [],
                    "bounds":bounds,"materials":len(o.data.materials)}
        expected={o.name:signature(o) for o in objects}
        original_actions=set(bpy.data.actions)
        try:
            bpy.ops.import_scene.gltf(filepath=str(target.resolve()))
            imported=[o for o in bpy.data.objects if o not in before and o.type=="MESH"]
            actual={o.name:signature(o) for o in imported}
            # Import into an occupied scene can append Blender numeric name suffixes.
            matched={}
            for name in expected:
                candidates=[n for n in actual if n==name or (n.startswith(name+".") and n[len(name)+1:].isdigit())]
                if len(candidates)==1: matched[name]=actual[candidates[0]]
            failures=[]
            for name,src in expected.items():
                dst=matched.get(name)
                if dst is None:
                    failures.append(name+":missing"); continue
                if src["morphs"]!=dst["morphs"]: failures.append(name+":morphs")
                if len(src["bounds"])!=len(dst["bounds"]) or any(abs(a-b)>0.0001 for x,y in zip(src["bounds"],dst["bounds"]) for a,b in zip(x,y)):
                    failures.append(name+":bounds")
                if src["materials"]!=dst["materials"]: failures.append(name+":materials")
            actions=[a.name for a in bpy.data.actions if a not in original_actions]
            audit["gltf_roundtrip"]={"mesh_count":len(imported),"expected_mesh_count":len(expected),"failures":failures,"imported_actions":actions,"passed":bool(imported) and len(imported)==len(expected) and not failures,"animation_playback_verified":False}
        finally:
            for o in list(bpy.data.objects):
                if o not in before: bpy.data.objects.remove(o,do_unlink=True)
        audit["glb_bytes"]=target.stat().st_size
        audit["releaseApproved"]=False
    finally:
        (out/"audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")

def cleanup(work,relative_files):
    """Delete only explicitly enumerated scratch files, never original or output trees."""
    root=Path(work).resolve()
    if root.name!="scratch":
        raise ValueError("Cleanup requires dedicated scratch directory")
    removed=[]
    for name in relative_files:
        p=(root/name).resolve()
        if not p.is_relative_to(root) or p.suffix not in {".tmp",".npy",".cache"}:
            raise ValueError("Unsafe cleanup target")
        if p.is_file():
            p.unlink()
            removed.append(name)
    return removed
