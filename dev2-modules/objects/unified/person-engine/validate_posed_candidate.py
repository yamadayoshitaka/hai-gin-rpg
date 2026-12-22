import bpy, sys, json, math
from pathlib import Path
from mathutils import Vector

def main():
    source, output = map(Path, sys.argv[sys.argv.index("--")+1:])
    output.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(source.resolve()))
    scene = bpy.context.scene
    meshes = [o for o in scene.objects if o.type == "MESH"]
    rigs = [o for o in scene.objects if o.type == "ARMATURE"]
    assert meshes and rigs
    def snapshot():
        deps = bpy.context.evaluated_depsgraph_get()
        result = {}
        for obj in meshes:
            ev = obj.evaluated_get(deps)
            m = ev.to_mesh()
            try:
                points = [tuple(ev.matrix_world @ v.co) for v in m.vertices]
                assert points and all(math.isfinite(c) for p in points for c in p)
                result[obj.name] = points
            finally:
                ev.to_mesh_clear()
        return result
    tracks = [(o,t,t.mute) for o in rigs if o.animation_data for t in o.animation_data.nla_tracks]
    for o,t,_ in tracks: t.mute = True
    for o in rigs:
        if o.animation_data: o.animation_data.action = None
        for b in o.pose.bones: b.matrix_basis.identity()
    scene.frame_set(0)
    base = snapshot()
    pts = [Vector(p) for group in base.values() for p in group]
    lo = Vector([min(p[i] for p in pts) for i in range(3)])
    hi = Vector([max(p[i] for p in pts) for i in range(3)])
    center = (lo+hi)/2
    extent = max(hi-lo)
    assert extent > 0
    bpy.ops.object.camera_add()
    cam = bpy.context.object
    scene.camera = cam
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = extent*1.25
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 720
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    for name, direction in [("front",(0,-1,0)),("side",(1,0,0)),("back",(0,1,0))]:
        cam.location = center + Vector(direction)*extent*3
        cam.rotation_euler = (center-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath = str((output/(name+".png")).resolve())
        bpy.ops.render.render(write_still=True)
    reports = []
    for rig, track, _ in tracks:
        for strip in track.strips:
            track.mute = False
            start,end = strip.frame_start,strip.frame_end
            samples = []
            for k in range(9):
                f = start+(end-start)*k/8
                scene.frame_set(int(f),subframe=f-int(f))
                posed = snapshot()
                assert all(len(posed[n])==len(base[n]) for n in base)
                delta = max((Vector(p)-Vector(q)).length for n in base for p,q in zip(posed[n],base[n]))
                samples.append({"frame":f,"maxDisplacement":delta})
            track.mute = True
            reports.append({"rig":rig.name,"animation":strip.action.name,"samples":samples})
    assert reports, "No imported NLA animations"
    result = {"source":source.name,"boundsExtent":extent,"animations":reports,"uniqueAnimations":len(set(r["animation"] for r in reports)),"visualApproval":False,"checks":["finite evaluated vertices","unchanged vertex count"],"limitations":["sampled frames only","no collision or likeness certification","camera assumes Z up and negative Y front"]}
    (output/"posed-validation.json").write_text(json.dumps(result,indent=2))
    assert result["uniqueAnimations"]>=16
if __name__ == "__main__": main()
