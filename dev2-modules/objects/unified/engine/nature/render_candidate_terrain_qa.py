"""DEV2 candidate-only terrain contact sheet. Never modifies registry or canonical 2D."""
import bpy, json, math, os, sys
from pathlib import Path
from mathutils import Vector
root=Path.cwd()
out=Path(os.environ.get("RUNNER_TEMP","/tmp"))/"dev2-terrain-candidate-qa"
out.mkdir(parents=True,exist_ok=True)
reg=json.loads((root/"dev2-modules/objects/registry.json").read_text())
ids=["NATURE_OAK_THICKET_BRANCHING_V2","FIELD_GUARDRAIL_HEWN_MODULAR_V2"]
results=[]
for ident in ids:
    item=next(x for x in reg["items"] if x["id"]==ident)
    assert not item["approved"] and not item["active"] and not item["registrationReady"]
    for lod in ("near","mid","far"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        info=item["candidateLodModels"][lod]
        path=root/info["repoPath"]
        assert path.is_file(),path
        bpy.ops.import_scene.gltf(filepath=str(path))
        objects=[o for o in bpy.context.scene.objects if o.type=="MESH"]
        assert objects,ident
        verts=[o.matrix_world @ v.co for o in objects for v in o.data.vertices]
        zmin=min(v.z for v in verts)
        # Non-destructive test fixture: align lowest vertex to terrain datum.
        for o in objects:o.location.z-=zmin
        bpy.ops.mesh.primitive_plane_add(size=50)
        terrain=bpy.context.object
        terrain.name="QA_ONLY_TERRAIN_NOT_EXPORTED"
        mat=bpy.data.materials.new("QA_ONLY_GROUND")
        mat.diffuse_color=(0.24,0.31,0.21,1)
        terrain.data.materials.append(mat)
        bpy.ops.object.light_add(type="AREA",location=(3,-4,7))
        bpy.context.object.data.energy=1100
        bpy.context.object.data.size=5
        world=bpy.context.scene.world
        if world:world.color=(0.3,0.3,0.3)
        scene=bpy.context.scene
        scene.render.engine="CYCLES"
        scene.cycles.samples=12
        scene.cycles.use_denoising=False
        for layer in scene.view_layers:
            layer.cycles.use_denoising=False
        scene.render.resolution_x=900
        scene.render.resolution_y=600
        scene.render.resolution_percentage=100
        scene.render.image_settings.file_format="PNG"
        for view,pos in (("front",(4,-6,3)),("side",(6,2,3)),("top",(0,-1,9))):
            bpy.ops.object.camera_add(location=pos)
            camera=bpy.context.object
            target=Vector((0,0,0.55))
            camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
            scene.camera=camera
            dest=out/f"{ident}-{lod}-{view}.png"
            scene.render.filepath=str(dest)
            bpy.ops.render.render(write_still=True)
            assert dest.stat().st_size>10000
            bpy.data.objects.remove(camera,do_unlink=True)
        results.append({"id":ident,"lod":lod,"triangles":sum(len(p.vertices)-2 for o in objects for p in o.data.polygons),"source":str(info["repoPath"]),"review":"PENDING_MANUAL_TERRAIN_REVIEW","devicePerformanceVerified":False,"approved":False})
(out/"report.json").write_text(json.dumps({"results":results,"formalApproval":False,"placementAllowed":False,"devicePerformanceVerified":False},ensure_ascii=False,indent=2))
print("QA_ONLY_RENDERED",len(results),"LOD scenes")
