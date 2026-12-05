"""P290 single-process Blender master, initial implemented stage: neutral regression.
Existing P289 checkpoint is consumed without recreating the source images.
This is NOT a complete character builder; missing anatomical, groom and action
stages must not be hidden behind a successful workflow status.
"""
import sys, json, math, hashlib, traceback, os
from pathlib import Path
import bpy, bmesh
import numpy as np
from PIL import Image
from mathutils import Vector

argv=sys.argv[sys.argv.index("--")+1:]
src,previous,out=map(lambda x:Path(x).resolve(),argv)
out.mkdir(parents=True,exist_ok=True)
audit={"character":"iris","stage":"NEUTRAL_REGRESSION_ONLY","blender_version":bpy.app.version_string,
       "run_id":os.environ.get("GITHUB_RUN_ID"),"source_commit":os.environ.get("GITHUB_SHA"),
       "releaseApproved":False,"full_pipeline_pass":False,"stages":{},
       "remaining":["camera/content approval","eye and mouth openings and anatomical integration",
                    "ear geometry","texture deghosting and illumination removal",
                    "independent groom and physics","expression/viseme/eye rig","P245 combined regression",
                    "full GLB and public viewer registry"]}
def save():
    (out/"pipeline_audit.json").write_text(json.dumps(audit,indent=2))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stage(name,fn):
    audit["stages"][name]={"status":"running"};save()
    try:
        data=fn()
        audit["stages"][name]={"status":"executed",**data};save()
    except Exception as e:
        audit["stages"][name]={"status":"failed","error":str(e),"traceback":traceback.format_exc()};save()
        raise
def restore():
    manifest=json.loads((src/"intake.json").read_text())
    prev=json.loads((previous/"audit.json").read_text())
    assert manifest["character"]==prev["character"]=="iris"
    assert len(manifest["cells"])==40 and manifest["cells"]==prev["source_hashes"]
    for rel,record in manifest["cells"].items():
        assert sha(src/rel)==record["png_sha256"],rel
    checkpoint=previous/"iris_P289_neutral.blend"
    assert sha(previous/"iris_P289_NEUTRAL_INCOMPLETE.glb")==prev["glb_sha256"]
    bpy.ops.wm.open_mainfile(filepath=str(checkpoint))
    assert len([o for o in bpy.data.objects if o.type=="MESH"])==1
    return {"input_cells":40,"previous_glb_sha256":prev["glb_sha256"],"checkpoint_sha256":sha(checkpoint)}
def geometry():
    ob=next(o for o in bpy.data.objects if o.type=="MESH")
    me=ob.data
    original=np.array([tuple(v.co) for v in me.vertices],dtype=np.float64)
    # P289 checkpoint has 226 rings of 256 vertices. Do not silently assume
    # topology after another model is introduced.
    w=256
    assert len(original)==226*w
    rings=original.reshape(-1,w,3)
    assert np.max(np.ptp(rings[:,:,2],axis=1))<1e-6
    z=rings[:,0,2]
    assert np.all(np.diff(z)<0)
    h=len(z)
    def metric(g):
        d2=np.diff(g[:,:,:2],n=2,axis=0)
        return float(np.quantile(np.linalg.norm(d2[4:-4],axis=2),.95))
    initial=metric(rings)
    # Smooth row curvature, but protect frontal center profile, side silhouette,
    # crown, neck cut and limit displacements relative to the original.
    t=np.arange(w)*2*np.pi/w
    protect=np.maximum(np.abs(np.cos(t))**16,np.abs(np.sin(t))**20)
    row=np.arange(h)
    taper=np.minimum(np.minimum(row/12,(h-1-row)/12),1)
    weight=taper[:,None]*(1-.90*protect[None,:])
    base=rings.copy();best=rings.copy();score=initial;trials=[]
    for strength in (.15,.30,.45):
        candidate=base.copy()
        for iteration in range(24):
            smooth=.5*(candidate[:-2,:,:2]+candidate[2:,:,:2])
            target=candidate[1:-1,:,:2]+strength*weight[1:-1,:,None]*(smooth-candidate[1:-1,:,:2])
            delta=target-base[1:-1,:,:2]
            norm=np.linalg.norm(delta,axis=-1,keepdims=True)
            target=base[1:-1,:,:2]+delta*np.minimum(1,.0018/np.maximum(norm,1e-12))
            candidate[1:-1,:,:2]=target
        value=metric(candidate)
        move=np.linalg.norm(candidate-base,axis=2)
        maxmove=float(move.max())
        outline=float(np.max(move[:,[0,64,128,192]]))
        allowed=maxmove<=.00181 and outline<=.0008 and np.isfinite(candidate).all()
        trials.append({"strength":strength,"iterations":24,"curvature_p95_m":value,
                       "max_move_m":maxmove,"outline_move_m":outline,"allowed":bool(allowed)})
        if allowed and value<score:best=candidate.copy();score=value
    for v,co in zip(me.vertices,best.reshape(-1,3)):v.co=tuple(co)
    me.update()
    bm=bmesh.new();bm.from_mesh(me)
    bad=sum(not e.is_manifold for e in bm.edges)
    bm.free();assert bad==0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/"iris_P290_neutral_checkpoint.blend"))
    return {"vertices":len(me.vertices),"nonmanifold_edges":bad,"before_p95_m":initial,
            "after_p95_m":score,"trials":trials,"improved":bool(score<initial),
            "visual_pass":False,"note":"Geometry metric only; no identity, anatomy or appearance approval."}
def render_and_export():
    scene=bpy.context.scene
    ob=next(o for o in bpy.data.objects if o.type=="MESH")
    camera=scene.camera
    assert camera and camera.type=="CAMERA"
    scene.render.engine="CYCLES";scene.cycles.use_denoising=False;scene.cycles.samples=24
    scene.render.resolution_x=512;scene.render.resolution_y=512
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG"
    target=Vector((0,-.012,.13))
    # Capture both untextured geometry and material render, so illumination
    # artifacts cannot be confused with actual surface discontinuities.
    original=ob.data.materials[0]
    gray=bpy.data.materials.new("P290 neutral geometry inspection")
    gray.use_nodes=True
    bs=gray.node_tree.nodes.get("Principled BSDF")
    bs.inputs["Base Color"].default_value=(.5,.5,.5,1)
    bs.inputs["Roughness"].default_value=.8
    sheet=Image.new("RGB",(3*512,4*512))
    for mode in ("geometry","texture"):
        ob.data.materials[0]=gray if mode=="geometry" else original
        for i,a in enumerate((0,45,90,180,270,315)):
            t=math.radians(a)
            camera.location=(math.sin(t)*.85,-math.cos(t)*.85,.13)
            camera.rotation_euler=(target-camera.location).to_track_quat("-Z","Y").to_euler()
            path=out/f"{mode}_{a:03}.jpg"
            scene.render.filepath=str(path)
            bpy.ops.render.render(write_still=True)
            with Image.open(path) as im:sheet.paste(im,(i%3*512,(i//3+(0 if mode=="geometry" else 2))*512))
    sheet.save(out/"iris_P290_regression_review.jpg",quality=94)
    ob.data.materials[0]=original
    blend=out/"iris_P290_NEUTRAL_REVIEW.blend"
    bpy.ops.wm.save_as_mainfile(filepath=str(blend))
    bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
    glb=out/"iris_P290_NEUTRAL_INCOMPLETE.glb"
    bpy.ops.export_scene.gltf(filepath=str(glb),export_format="GLB",use_selection=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    meshes=[o for o in bpy.data.objects if o.type=="MESH"]
    assert len(meshes)==1 and meshes[0].data.uv_layers
    assert any(n.type=="TEX_IMAGE" and n.image for m in meshes[0].data.materials for n in m.node_tree.nodes)
    bpy.ops.wm.open_mainfile(filepath=str(blend))
    return {"glb_sha256":sha(glb),"glb_bytes":glb.stat().st_size,"glb_reimported":True,
            "blend_reopened":True,"image_material_present":True,"render_count":12}
save()
stage("resume_verified_checkpoint",restore)
stage("bounded_continuity_regression",geometry)
stage("real_geometry_and_texture_render_export",render_and_export)
audit["status"]="PARTIAL_REVIEW_ONLY"
audit["next_stage"]="correct projection ghosting; integrate calibrated anatomical geometry"
save()
print("P290 MASTER AUDIT",json.dumps(audit,ensure_ascii=False))
