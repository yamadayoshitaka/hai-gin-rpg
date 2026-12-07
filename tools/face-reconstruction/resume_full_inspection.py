"""P380 experimental full-head assembly from the single existing character sheet.
All geometry creation, mesh splitting, UV and shape-key work executes in Blender.
Source evidence, inferred geometry and failed checks remain distinct.
"""
import bpy,bmesh,math,os,json,runpy,traceback,subprocess,tempfile,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p386");O.mkdir(parents=True,exist_ok=True)
P=Path("work/p379");N=Path("work/p360/native")
A={"revision":"P398","status":"failure","releaseApproved":False,"quality_pass":False,"parts":{},"stages":{},"errors":[]}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
_started=time.monotonic();_previous_stage=_started
def stage(name):
    global _previous_stage
    now=time.monotonic();A.setdefault("stage_timing_seconds",{})[name]=round(now-_previous_stage,3);A["elapsed_seconds"]=round(now-_started,3);_previous_stage=now
    A["stages"][name]="done";save()
def material(name,col):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    p=m.node_tree.nodes.get("Principled BSDF");p.inputs["Base Color"].default_value=(*col,1);p.inputs["Roughness"].default_value=.65
    return m
def mesh(name,verts,faces,mat=None):
    m=bpy.data.meshes.new(name);m.from_pydata(np.asarray(verts).tolist(),[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    if mat:m.materials.append(mat)
    for p in m.polygons:p.use_smooth=True
    return o
def montage(items,name,cols=4,cell=320):
    if not items:return
    im=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(32,32,35));d=ImageDraw.Draw(im)
    for i,(p,label) in enumerate(items):
        p=ImageOps.contain(p.convert("RGB"),(cell-4,cell-4));x=i%cols*cell;y=i//cols*(cell+24)
        im.paste(p,(x+(cell-p.width)//2,y+(cell-p.height)//2));d.text((x+4,y+cell+3),label,fill="white")
    im.save(O/name,quality=95)

def main():
    import hashlib
    global A
    A=json.loads((O/"audit.json").read_text())
    assert A["revision"]=="P398" and A["mode"]=="FULL" and not A["releaseApproved"]
    assert all(A["stages"].get(n)=="done" for n in ("animations_exported","full_checkpoint_exported","hair360_rendered","neutral_renders"))
    assert all(k in A for k in ("eye_aperture","blink_metrics","mouth_aperture","hair_dimension_comparison"))
    assert set(A["mouth_aperture"])==set("AIUEO"),"mouth tests not complete; use earlier-stage reconstruction"
    pre=json.loads(Path("work/p397_input/input_audit.json").read_text())
    source=Path(os.environ["FACE_SHEET"])
    assert source.is_file() and hashlib.sha256(source.read_bytes()).hexdigest()==pre["sha256"],"source sheet changed"
    candidate=O/"complete_candidate_INCOMPLETE.blend";glb=O/"complete_candidate_INCOMPLETE.glb"
    assert candidate.is_file() and glb.is_file()
    glb_sha=hashlib.sha256(glb.read_bytes()).hexdigest()
    # Recreate only the native source crops using the original input splitter.
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py")
    assert len(list(N.glob("*.png")))==34
    bpy.ops.wm.open_mainfile(filepath=str(candidate.resolve()))
    p391=runpy.run_path("tools/face-reconstruction/p391_quality.py")
    D=json.loads((O/"action_source_landmarks.json").read_text())
    scene=bpy.context.scene;cam=scene.camera
    skin=bpy.data.objects["Character_skin_continuous"]
    hair_rig=bpy.data.objects.get("Character_hair_rig")
    hair_chains=bool(A.get("hair_bones",{}).get("chains"))
    morphs={k.name:None for k in skin.data.shape_keys.key_blocks if k.name!="Basis"}
    actions={"joy":"expr_joy","anger":"expr_anger","sadness":"expr_sadness","fun":"expr_fun","surprise":"expr_surprise","confusion":"expr_confusion","shy":"expr_shy","resolve":"expr_resolve",**{k:"viseme_"+k for k in "AIUEO"}}
    action_records=A["actions"];region_ids=["lid_upper_L","lid_lower_L","lid_upper_R","lid_lower_R","lip_upper","lip_lower","nose"]
    metrics=A["actual_bald_silhouettes"];eye_metrics=A["eye_aperture"];mouthmetrics=A["mouth_aperture"];hair_measure=A["hair_dimension_comparison"]
    # Diagnostic changes are in memory only; the unchanged checkpoint GLB
    # and BLEND are deliberately retained without a second expensive export.
    scene.frame_set(1)
    for ob in scene.objects:
        if ob.type=="MESH":ob.hide_render=False
        ids=[ob]
        if ob.type=="MESH" and ob.data.shape_keys:ids.append(ob.data.shape_keys)
        for block in ids:
            ad=block.animation_data
            if ad is not None and ad.action is not None:ad.action=None
        if ob.type=="MESH" and ob.data.shape_keys:
            for k in list(ob.data.shape_keys.key_blocks)[1:]:k.value=0
    bpy.context.view_layer.update()
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard";scene.display.shading.background_type="WORLD";scene.world.color=(.13,.13,.13)
    cache_file=O/"resume_render_cache.json"
    completed_renders=set(json.loads(cache_file.read_text())) if cache_file.is_file() else set()
    # Cache is confined to this checkpoint and these combined diagnostic poses.
    reused=[]
    A["resume"]={"source_run":os.environ["RESUME_RUN"],"checkpoint_sha256":glb_sha,"skipped_completed_stages":list(A["stages"]),"geometry_changed":False,"reused_render_files":reused}
    save()
    def render(name,a=0,e=0,kind="TEXTURE",flat=False,center=(0,0,.5),zoom=1.24):
        output=(O/name).resolve()
        if name in completed_renders and output.is_file():
            try:
                with Image.open(output) as im:im.verify()
                reused.append(name);return Image.open(output).copy()
            except Exception:pass
        c=Vector(center);aa,ee=math.radians(a),math.radians(e);cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=zoom
        scene.display.shading.light="FLAT" if flat else "STUDIO";scene.display.shading.color_type=kind;scene.display.shading.single_color=(.72,.57,.49)
        scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.render.image_settings.file_format="PNG" if name.endswith(".png") else "JPEG";scene.render.image_settings.quality=95
        output=(O/name).resolve()
        with tempfile.TemporaryDirectory() as td:
            rt=time.monotonic();cp=Path(td)/"view.blend";bpy.ops.wm.save_as_mainfile(filepath=str(cp),copy=True,compress=False)
            env=os.environ.copy();env.update(LIBGL_ALWAYS_SOFTWARE="1",LP_NUM_THREADS="2",OMP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true")
            expr="import bpy;bpy.context.scene.render.filepath="+repr(str(output))+";bpy.ops.render.render(write_still=True)"
            for i in range(3):
                try:
                    if output.exists():output.unlink()
                    r=subprocess.run([bpy.app.binary_path,"-b",str(cp),"-t","2","--python-exit-code","1","--python-expr",expr],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
                    (O/(Path(name).stem+"_render.log")).write_bytes(r.stdout)
                    if r.returncode==0 and output.is_file():
                        with Image.open(output) as im:im.verify()
                        A.setdefault("render_timing_seconds",{})[name]=round(time.monotonic()-rt,3)
                        completed_renders.add(name);cache_file.write_text(json.dumps(sorted(completed_renders)));save()
                        return Image.open(output).copy()
                except Exception as exc:print("retry",exc,flush=True)
        raise RuntimeError("render failed: "+name)

    if not A.get("combined_pose_audit",{}).get("poses"):
        A["combined_pose_audit"]=p391["pose_metrics"](skin,morphs,O,scene,render,montage,material,N,actions,D)
    assert set(A["combined_pose_audit"]["poses"])=={"joy","anger","sadness","fun"}
    assert hashlib.sha256(glb.read_bytes()).hexdigest()==glb_sha
    A["resume"]["elapsed_seconds"]=round(time.monotonic()-_started,3)
    stage("full_inspection_completed")
    A["status"]="review_only";A["quality_pass"]=False
    A["checks"]={"explicit_hair_input":bool(A.get("hair_source_evidence",{}).get("explicit_hair_only")),"hairline_observed":A.get("hair_source_evidence",{}).get("observed_azimuth_fraction",0)>=.95,"all_bald_iou_90":all(v["iou"]>=.90 for v in metrics.values()),"patch_assy":A["patch_assy"]["passed"],"all_required_morphs":all(action_records.get(n,{}).get("passed",False) for n in actions),"all_patch_regions":all(A["parts"].get(n,{}).get("passed",False) for n in list(region_ids)+["ear_L","ear_R"]),"hair_generated":bool(A["parts"].get("hair",{}).get("passed",False)),"hair_bone_chains":bool(hair_chains),"hair_sway_proxy":hair_rig is not None and float(hair_rig.get("safe_sway_amplitude_proxy",0.))>0,"hair_regression_nonregression":len(A.get("hair_stage_regression",{}))==8 and all(not d["accepted"] or d["trial"]>d["local_mask_proxy_before"] for d in A["hair_stage_regression"].values()),"eye_aperture_90":all(v["visible_iou"]>=.90 for v in eye_metrics.values()),"mouth_aperture_90":len(mouthmetrics)==5 and all(v["visible_mouth_iou"]>=.90 for v in mouthmetrics.values()),"oral_slit":A["oral_slit"]["passed"],"neck_width_10pct":all(d["neck_mean_width_error"] is not None and d["neck_mean_width_error"]<=.10 for d in metrics.values()),"skin_color_nonregression":A["skin_color"]["after_mae"]<=A["skin_color"]["before_mae"]+.005,"hair_mask_proxy_90":len(hair_measure)>=3 and all(d["visible_mask_iou_proxy"]>=.90 for d in hair_measure.values()),"identity_approved":False,"oral_collision_verified":False,"hair_strand_quality_verified":False}
    A["checks"]["blink_both_render_closed"]=A.get("blink_metrics",{}).get("blink",{}).get("remaining_ratio",1.)<=.05
    A["checks"]["ear_geometry_intersection_clear"]=A["ear_geometry"]["passed_proxy"]
    A["checks"]["ear_texture_projection"]=A["ear_texture"]["passed_proxy"]
    A["checks"]["ear_coverage_90"]=A["ear_coverage"]["passed_proxy"]
    A["checks"]["speech_closure"]=A["speech_quality"]["passed_proxy"]
    A["checks"]["continuous_skin_visual_verified"]=False
    A["checks"]["hair360_observed_90"]=A.get("hair360",{}).get("all_observed_90",False)
    A["checks"]["hair_collision_proxy_clear"]=A.get("hair_collision",{}).get("after",{}).get("penetrating_vertices_proxy",-1)==0
    A["checks"]["combined_closure"]=bool(A.get("combined_pose_audit",{}).get("poses")) and all(q["closed_eye_ratio"]<=.05 and q["closed_mouth_visible_pixels"]<=q["neutral_mouth_pixels"]+5 for q in A["combined_pose_audit"]["poses"].values())
    A["limitations"]=["Open facial skin patches share neutral and morph boundaries; not closed independently sculpted organs.","Eye globe visibility and actual source aperture still require validation.","Hair guides and oral interior are inferred. No strand-level likeness or collision approval.","Source views have uncalibrated relative depth and low native resolution.","Voice synchronization not tested without audio.","No automatic publication of unapproved candidate."]
    save()
    # Stage completion is distinct from quality. The workflow must remain
    # failure/review-only when any required verification is missing.
    if not all(A["checks"].values()):raise RuntimeError("full pipeline rendered; final quality or required verification incomplete")

try:main()
except Exception as exc:
    A["errors"].append(str(exc));save();traceback.print_exc();raise
