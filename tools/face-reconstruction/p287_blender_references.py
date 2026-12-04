"""Real Blender reference preparation, not a reconstructed head.
Loads checked candidate PNGs into a .blend reference scene. Camera poses and
metric scale are nominal; content and calibration still require verification.
"""
import sys, json, math
from pathlib import Path
import bpy
from mathutils import Vector
args=sys.argv[sys.argv.index("--")+1:]
source,out=map(Path,args)
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
manifest=json.loads((source/"intake.json").read_text())
assert len(manifest["cells"])==40
angles=dict(zip("front front45 side90 back side270 front315".split(),(0,45,90,180,270,315)))
for group in sorted({p.split("/")[0] for p in manifest["cells"]}):
    coll=bpy.data.collections.new(group);scene.collection.children.link(coll)
    for rel in sorted(p for p in manifest["cells"] if p.startswith(group+"/")):
        path=source/rel
        image=bpy.data.images.load(str(path.resolve()),check_existing=True)
        image.pack()
        stem=path.stem
        o=bpy.data.objects.new(rel,None);coll.objects.link(o)
        o.empty_display_type="IMAGE";o.data=image
        o.empty_display_size=.4
        o["source_sha256"]=manifest["cells"][rel]["png_sha256"]
        o["calibrated"]=False
        a=math.radians(angles.get(stem,0))
        o.location=(math.sin(a)*.5,-math.cos(a)*.5,.18)
        o.rotation_euler=(math.pi/2,0,a)
        o.hide_render=True
        if group!="01_bald":o.hide_set(True)
        if group=="01_bald":
            cam=bpy.data.cameras.new("camera_"+stem)
            cam.type="ORTHO";cam.ortho_scale=.4
            co=bpy.data.objects.new(cam.name,cam);coll.objects.link(co)
            co.location=(math.sin(a)*1.5,-math.cos(a)*1.5,.18)
            co.rotation_euler=(Vector((0,0,.18))-co.location).to_track_quat("-Z","Y").to_euler()
            if stem=="front":scene.camera=co
scene["character"]=manifest["character"]
scene["state"]="REFERENCE_SCENE_ONLY"
scene["calibration_verified"]=False
scene["releaseApproved"]=False
bpy.ops.wm.save_as_mainfile(filepath=str((out/"references.blend").resolve()))
bpy.ops.wm.open_mainfile(filepath=str((out/"references.blend").resolve()))
assert sum(o.type=="EMPTY" and o.empty_display_type=="IMAGE" for o in bpy.data.objects)==40
audit={"character":manifest["character"],"blender_version":bpy.app.version_string,
       "reference_images":40,"blend_reopened":True,"blender_executed":True,
       "geometry_generated":False,"calibration_verified":False,"releaseApproved":False}
(out/"blender_reference_audit.json").write_text(json.dumps(audit,indent=2))
print(json.dumps(audit))
