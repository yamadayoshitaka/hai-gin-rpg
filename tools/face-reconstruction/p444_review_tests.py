"""P444 inspection, actual render and evaluated geometry.
No automated release approval. Report diagnostic failures after saving JPG."""
import math,json
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image

def face(scene,skin,O,A,montage,save):
    scene.frame_set(1);bpy.context.view_layer.update()
    meshes=[o for o in scene.objects if o.type=="MESH" and not o.hide_render]
    parts=[o for o in meshes if o!=skin and any(t in o.name.lower() for t in ("ear","eye","lid","brow","lash"))]
    old=[(o,o.hide_render) for o in meshes]
    cam=scene.camera;sh=scene.display.shading
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=1024;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=97
    sh.background_type="WORLD";sh.light="STUDIO";sh.show_shadows=False;sh.show_cavity=False;sh.show_specular_highlight=False
    sh.single_color=(.61,.61,.61);scene.world.color=(.13,.13,.13);scene.view_settings.view_transform="Standard"
    pics=[];stats={}
    for n,angle in (("front",0),("left",90),("right",270),("left45",45),("right45",315)):
        a=math.radians(angle);c=Vector((0,0,.62));cam.location=c+Vector((math.sin(a),-math.cos(a),0))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=.94
        images={}
        try:
            for mode in ("texture_all","clay_all","texture_skin_only"):
                for o,h in old:o.hide_render=h or (mode=="texture_skin_only" and o!=skin)
                sh.color_type="SINGLE" if mode=="clay_all" else "TEXTURE"
                f=O/("p444_face_test_"+n+"_"+mode+".jpg")
                scene.render.filepath=str(f.resolve());bpy.ops.render.render(write_still=True)
                im=Image.open(f).convert("RGB").copy();images[mode]=np.asarray(im,float)/255
                pics.append((im,n+" "+mode))
            # The skin-only comparison exposes baked-in duplicate eye/ear
            # patterns. Numerical bright-ridge candidates are not proof of
            # defects; retain images for actual human inspection.
            q=images["texture_all"];clay=images["clay_all"]
            roi=q[265:665,110:915];cr=clay[265:665,110:915]
            bright=(roi.min(axis=2)>.70)&((roi.max(axis=2)-roi.min(axis=2))<.15)
            stats[n]={"bright_low_chroma_candidate_pixels":int(bright.sum()),"mean_clay_texture_difference":float(np.mean(abs(roi-cr))),"skin_only_comparison_saved":True}
        finally:
            for o,h in old:o.hide_render=h
    montage(pics,"p444_face_artifact_review.jpg",cols=3,cell=512)
    A["p444_face_tests"]={"eye_white_artifact":"visual_review_required","ear_duplicate_texture":"visual_review_required","mesh_vs_texture":"three_actual_render_modes","separate_eye_ear_related_objects":[o.name for o in parts],"views":stats,"automatic_visual_pass":False}
    save()

def motion(scene,skin,parts,rig,chains,amp,baseline,trials,O,A,montage,save):
    def tree_for(o,dg):
        ev=o.evaluated_get(dg);m=ev.to_mesh()
        try:
            v=[ev.matrix_world@q.co for q in m.vertices];m.calc_loop_triangles()
            t=[tuple(q.vertices) for q in m.loop_triangles]
            return BVHTree.FromPolygons(v,t,all_triangles=True)
        finally:ev.to_mesh_clear()
    # Exercise neutral, interpolated sway and every existing expression
    # peak, each with negative, zero and positive hair sway.
    fpath=O.parent/"p386"/"frames.json"
    clips=json.loads(fpath.read_text()).get("clips",{}) if fpath.is_file() else {}
    poses={1}
    for v in clips.values():
        if isinstance(v,dict) and "peak_frame" in v:poses.add(int(v["peak_frame"]))
    records=[]
    for f in sorted(poses):
        scene.frame_set(f);bpy.context.view_layer.update()
        for sign in (-1,0,1):
            for names,_,_ in chains.values():
                for j,n in enumerate(names):rig.pose.bones[n].rotation_euler=(0,0,sign*amp*(j+1)/3)
            bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();st=tree_for(skin,dg)
            per={}
            for ob in parts:
                eo=ob.evaluated_get(dg);me=eo.to_mesh()
                try:
                    deep=0;min_d=0.
                    for i in range(0,len(me.vertices),max(1,len(me.vertices)//1600)):
                        p=eo.matrix_world@me.vertices[i].co;h,n,_,_=st.find_nearest(p)
                        if h is not None:
                            d=float((p-h).dot(n));min_d=min(min_d,d);deep+=int(d<-.003)
                    per[ob.name]={"deep_vertex_samples":deep,"min_signed_distance":min_d}
                finally:eo.to_mesh_clear()
            records.append({"face_frame":f,"sway_sign":sign,"parts":per})
    # Additional actual in-between frames, with the animated rig evaluated.
    for f in (241,245,249,253,257,261,265,269,273):
        scene.frame_set(f);bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();st=tree_for(skin,dg)
        per={}
        for ob in parts:
            eo=ob.evaluated_get(dg);me=eo.to_mesh()
            try:
                hits=0
                for i in range(0,len(me.vertices),max(1,len(me.vertices)//1600)):
                    p=eo.matrix_world@me.vertices[i].co;h,n,_,_=st.find_nearest(p)
                    if h is not None:hits+=int((p-h).dot(n)<-.003)
                per[ob.name]=hits
            finally:eo.to_mesh_clear()
        records.append({"animation_frame":f,"parts":per})
    scene.frame_set(1)
    for names,_,_ in chains.values():
        for n in names:rig.pose.bones[n].rotation_euler=(0,0,0)
    bpy.context.view_layer.update()
    clear=all(all((v["deep_vertex_samples"] if isinstance(v,dict) else v)==0 for v in r["parts"].values()) for r in records)
    A["p444_motion_tests"]={"nonzero_motion":bool(amp),"amplitude":amp,"independent_chains":list(chains),"sampled_clearance_pass":bool(clear and amp>0),"neutral_trial_contacts":baseline,"trial_candidates":trials,"records":records,"expression_frames_available":len(poses)>1,"continuous_clearance_verified":False}
    save()
    # Save all candidate assets regardless of diagnostic pass.
    bpy.ops.object.select_all(action="DESELECT")
    for ob in scene.objects:
        if ob.type in ("MESH","ARMATURE") and ob.name.startswith("Character_"):ob.select_set(True)
    bpy.context.view_layer.objects.active=rig
    bpy.ops.export_scene.gltf(filepath=str((O/"p444_assembly_animated_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True,export_animations=True,export_morph=True)
    A["p444_full_pipeline"]={"completed":True,"visual_approval":False,"releaseApproved":False}
    save()
