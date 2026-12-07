"""P404: regress exact P402 assembled geometry against original registered
source masks. One shared vertex solution, then propagate to all part seams.
95% target applies to observed source directions only."""
import bpy, math, os, json, runpy, hashlib, tempfile, subprocess, time, traceback
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p404");O.mkdir(parents=True,exist_ok=True)
S=Path("work/p386");N=Path("work/p360/native")
A={"status":"in_progress","releaseApproved":False,"target_iou":.95,"trials":[],"observed_vs_inferred_distinct":True}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
def coords(me):
    p=np.empty(len(me.vertices)*3,np.float32);me.vertices.foreach_get("co",p);return p.reshape(-1,3).astype(float)
def setv(me,p):
    me.vertices.foreach_set("co",np.asarray(p,np.float32).ravel());me.update()
def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
def signed(m):return ndi.distance_transform_edt(~m)-ndi.distance_transform_edt(m)
def material(name,c):
    m=bpy.data.materials.new(name);m.diffuse_color=(*c,1);return m
def montage(items,name,cols=4,cell=320):
    im=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(29,29,32));d=ImageDraw.Draw(im)
    for i,(p,label) in enumerate(items):
        p=ImageOps.contain(p.convert("RGB"),(cell-4,cell-4));x=i%cols*cell;y=i//cols*(cell+24)
        im.paste(p,(x+(cell-p.width)//2,y+(cell-p.height)//2));d.text((x+4,y+cell+3),label,fill="white")
    im.save(O/name,quality=95)
def main():
    pre=json.loads(Path("work/p397_input/input_audit.json").read_text())
    assert hashlib.sha256(Path(os.environ["FACE_SHEET"]).read_bytes()).hexdigest()==pre["sha256"],"source changed"
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py")
    candidates=list(Path("restored_p403").rglob("P403_hair_parts_REVIEW.blend"))
    assert len(candidates)==1,candidates
    A["source_sha256"]=pre["sha256"];A["p403_checkpoint_sha256"]=hashlib.sha256(candidates[0].read_bytes()).hexdigest()
    bpy.ops.wm.open_mainfile(filepath=str(candidates[0].resolve()))
    scene=bpy.context.scene;cam=scene.camera
    hair=bpy.data.objects["P402_global_hair_envelope"];skin=bpy.data.objects["Character_skin_continuous"]
    parts=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_hair_")]
    assert len(parts)>=5
    start=coords(hair.data);P=start.copy()
    tree=cKDTree(start);mapping={}
    for o in parts:
        q=coords(o.data);dist,idx=tree.query(q)
        assert float(dist.max())<1e-5,(o.name,"seam coordinate mismatch",float(dist.max()))
        mapping[o]=idx
    A["shared_seam_mapping"]={o.name:len(idx) for o,idx in mapping.items()}
    before=bpy.data.objects.get("P402_before_assembly")
    if before:before.hide_render=True;before.hide_set(True)
    hair.hide_set(False);hair.hide_render=False
    for o in parts:o.hide_render=True;o.hide_set(True)
    for o in scene.objects:
        if o.type=="MESH" and o not in parts and o!=hair and o!=before:
            o.hide_render=False;o.hide_set(False)
    scene.frame_set(1);bpy.context.view_layer.update()
    refs={};source={};views={};ear={}
    reg=json.loads((S/"p397_registration.json").read_text())
    measures=json.loads((S/"p399_feature_measurements.json").read_text())
    helper=runpy.run_path("tools/face-reconstruction/p400_hair_regrow.py")
    for n,a in src["ANGLES"].items():
        q=src["prepare"](Image.open(N/("bald_"+n+".png")),"bald")
        v={"q":q,"a":a,"h":q["bottom"]-q["top"],"cx":float(np.median(q["center"][145:365]))}
        views[n]=v;hd=reg[n];k=1.24*v["h"]/512;sc=hd["scale"];ox,oy=hd["offset"]
        af=(k/sc,0,(v["cx"]-k*256-ox)/sc,0,k/sc,(q["top"]+v["h"]/2-k*256-oy)/sc)
        im=Image.open(S/("p399_clean_"+n+".png")).convert("L")
        refs[n]=np.asarray(im.transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
        if "ribbon" in measures.get(n,{}):
            refs[n]|=helper["source_mask"](measures[n]["ribbon"],v,hd)
        raw=Image.open(N/("hair_"+n+".png")).convert("RGB")
        rx=im.width/raw.width;ry=im.height/raw.height
        source[n]=raw.transform((512,512),Image.Transform.AFFINE,(af[0]/rx,0,af[2]/rx,0,af[4]/ry,af[5]/ry),Image.Resampling.BICUBIC,fillcolor=(30,30,30))
        assert refs[n].sum()>100,n
        if n in ("left90","right90"):
            bf=(k,0,v["cx"]-k*256,0,k,q["top"]+v["h"]/2-k*256)
            ear[n]=np.asarray(Image.open(S/("p398_ear_"+n+"_exposed.png")).convert("L").transform((512,512),Image.Transform.AFFINE,bf,Image.Resampling.NEAREST))>0
    A["observed_directions"]=list(views);A["unobserved_directions"]="all intermediate azimuths and vertical rotations; geometry checks only"
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard";scene.display.shading.background_type="WORLD";scene.world.color=(.12,.12,.12)
    scene.display.shading.light="STUDIO";scene.display.shading.color_type="MATERIAL";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False
    bpy.context.preferences.filepaths.save_version=0
    white=material("P404 mask white",(1,1,1));black=material("P404 mask black",(0,0,0))
    def camera(a,e):
        c=Vector((0,0,.5));aa,ee=math.radians(a),math.radians(e)
        cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=1.24
    def render(path,a,e=0,mask=False):
        camera(a,e);out=Path(path).resolve()
        scene.render.image_settings.file_format="PNG" if mask else "JPEG";scene.render.image_settings.quality=95
        old=[];world=tuple(scene.world.color)
        try:
            if mask:
                scene.world.color=(0,0,0);scene.display.shading.light="FLAT"
                for o in scene.objects:
                    if o.type!="MESH" or o.hide_render:continue
                    mats=list(o.data.materials);old.append((o,mats));o.data.materials.clear();o.data.materials.append(white if o==hair else black)
            else:scene.display.shading.light="STUDIO"
            with tempfile.TemporaryDirectory() as td:
                cp=Path(td)/"view.blend";bpy.ops.wm.save_as_mainfile(filepath=str(cp),copy=True,compress=False)
                env=os.environ.copy();env.update(LIBGL_ALWAYS_SOFTWARE="1",LP_NUM_THREADS="2",OMP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true")
                expr="import bpy;bpy.context.scene.render.filepath="+repr(str(out))+";bpy.ops.render.render(write_still=True)"
                for _ in range(2):
                    if out.exists():out.unlink()
                    result=subprocess.run([bpy.app.binary_path,"-b",str(cp),"-t","2","--python-exit-code","1","--python-expr",expr],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=75)
                    if result.returncode==0 and out.is_file():return Image.open(out).copy()
                raise RuntimeError("render failed "+str(out))
        finally:
            scene.world.color=world;scene.display.shading.light="STUDIO"
            for o,mats in old:
                o.data.materials.clear()
                for m in mats:o.data.materials.append(m)
    def measure():
        got={}
        with tempfile.TemporaryDirectory() as td:
            for n,v in views.items():
                im=render(Path(td)/(n+".png"),v["a"],mask=True)
                got[n]=np.asarray(im.convert("RGB")).max(axis=2)>127
        return got,{n:iou(got[n],refs[n]) for n in views}
    def ear_score(g):return {n:float((g[n]&m).sum()/max(1,m.sum())) for n,m in ear.items()}
    def overlay(got,n):
        im=np.asarray(source[n],dtype=float).copy();r=refs[n];g=got[n]
        for m,c in ((r&g,(35,220,100)),(r&~g,(240,60,55)),(g&~r,(55,130,245))):
            im[m]=.46*im[m]+.54*np.array(c)
        return Image.fromarray(np.uint8(np.clip(im,0,255)))
    base_masks,base=measure();got=base_masks;score=dict(base);base_ear=ear_score(got)
    A["baseline_iou"]=base;A["baseline_exposed_ear_coverage_error"]=base_ear
    montage([(overlay(got,n),n+" baseline %.2f%%"%(base[n]*100)) for n in views],"overlay_before.jpg",cols=5,cell=320);save()
    # Inverse project missing/excess pixels into an occupancy volume.
    # Start from P402 partition grid and exact P403 mesh. No unaccepted
    # candidate replaces the retained original shape.
    grids=list(Path("restored_grid").rglob("volume_labels.npz"));assert len(grids)==1,grids
    d=np.load(grids[0],allow_pickle=False);names=d["part_names"].tolist()
    sculpt=runpy.run_path("tools/face-reconstruction/p404_volume_sculpt.py")["Sculpt"](d["labels"],d["origin"],float(d["step"]),skin,views,refs,ear,source)
    vol=sculpt.base.copy()
    original_mesh=hair.data;best_mesh=original_mesh
    original_material=list(original_mesh.materials)
    baseline_bad=sculpt.penetration(original_mesh);best_bad=baseline_bad
    A["baseline_neutral_penetration_fraction"]=baseline_bad
    A["candidate_method"]="inverse project missing/excess regions, add/remove voxels, smooth shared SDF, remesh, render and accept"
    deadline=time.monotonic()+float(os.environ.get("P404_FIT_SECONDS","570"))
    accepted=0;plateau=0;best_trial=None;best_trial_score=-1.
    for it in range(1,41):
        if min(score.values())>=.95 or time.monotonic()>deadline or plateau>=8:break
        focus=min(score,key=score.get)
        add,cut=((.024,.006),(.042,.012),(.060,.018),(.018,.012),(.080,.024),(.035,.006),(.105,.018),(.055,.006))[plateau%8]
        candidate,report=sculpt.propose(vol,got,add,cut,focus)
        if candidate.sum()<2000 or np.array_equal(candidate,vol):
            plateau+=1;A["trials"].append({"iteration":it,"accepted":False,"reason":"empty or unchanged volume",**report});save();continue
        me=sculpt.surface(candidate,"P404_volume_%02d"%it)
        for m in original_material:me.materials.append(m)
        hair.data=me;bpy.context.view_layer.update()
        try:
            ng,ns=measure();ne=ear_score(ng);bad=sculpt.penetration(me)
            gain=sum(ns.values())-sum(score.values())
            # Allow a limited trade-off between views during search,
            # never silently accept a large loss or extra penetration.
            checks={"improvement":gain>.001,"minimum_direction":min(ns.values())>=min(score.values())-.003,
                    "per_view":all(ns[n]>=base[n]-.015 for n in ns),
                    "ear":all(ne[n]<=base_ear[n]+.004 for n in ne),
                    "penetration":bad<=baseline_bad+.002}
            ok=all(checks.values())
            A["trials"].append({"iteration":it,"after":ns,"before":dict(score),"ear_error":ne,"penetration":bad,"checks":checks,"accepted":ok,**report})
            total=sum(ns.values())
            if total>best_trial_score:
                best_trial_score=total;best_trial=it
                montage([(overlay(ng,n),n+" candidate %.2f%%"%(ns[n]*100)) for n in views],"best_volume_candidate_overlay.jpg",cols=5,cell=320)
                im=render(O/"best_volume_candidate_front.jpg",0);im=render(O/"best_volume_candidate_back.jpg",180)
            if ok:
                prev=best_mesh;best_mesh=me;vol=candidate;got=ng;score=ns;best_bad=bad;accepted+=1;plateau=0
                if prev!=original_mesh and prev.users==0:bpy.data.meshes.remove(prev)
                np.savez_compressed(O/"accepted_volume.npz",volume=vol,origin=sculpt.origin,step=sculpt.step)
            else:plateau+=1
        finally:
            hair.data=best_mesh;bpy.context.view_layer.update()
            if me!=best_mesh and me.users==0:bpy.data.meshes.remove(me)
        A["current_iou"]=score;A["accepted_iterations"]=accepted;save()
        print("P404 volume fit",it,score,"accepted",accepted,"plateau",plateau,flush=True)
    A["best_inspection_candidate_iteration"]=best_trial
    A["stop_reason"]="target_95" if min(score.values())>=.95 else "plateau" if plateau>=8 else "time_budget_or_iteration_limit"
    # Add original-derived strand flow relief to the best retained shape,
    # including the original P403 shape if all volume candidates failed.
    # Keep the detailed trial image even if its geometry is rejected.
    A["detail_trials"]=[]
    for strength in (1.,.5):
        if time.monotonic()>deadline+75:break
        me,report=sculpt.detail(best_mesh,strength)
        hair.data=me;bpy.context.view_layer.update()
        try:
            ng,ns=measure();ne=ear_score(ng);bad=sculpt.penetration(me)
            ok=all(ns[n]>=score[n]-.002 for n in ns) and all(ne[n]<=base_ear[n]+.004 for n in ne) and bad<=baseline_bad+.002
            A["detail_trials"].append({"strength":strength,"before":dict(score),"after":ns,"accepted":ok,**report})
            render(O/("detail_trial_%s.jpg"%strength),45)
            if ok:
                prev=best_mesh;best_mesh=me;score=ns;got=ng;best_bad=bad
                if prev!=original_mesh and prev.users==0:bpy.data.meshes.remove(prev)
        finally:
            hair.data=best_mesh;bpy.context.view_layer.update()
            if me!=best_mesh and me.users==0:bpy.data.meshes.remove(me)
        save()
        if ok:break
    # Repartition the corrected shared surface, including new topology.
    # Existing part material names and semantic identity are retained.
    old_materials={o.name.removeprefix("Character_hair_"):list(o.data.materials) for o in parts}
    for o in parts:bpy.data.objects.remove(o,do_unlink=True)
    P,F,fl=sculpt.label_faces(best_mesh,names)
    normals=np.array([tuple(v.normal) for v in best_mesh.vertices])
    parts=[];mapping={};A["parts"]={}
    for i,name in enumerate(names,1):
        ff=F[fl==i]
        if not len(ff):A["parts"][name]={"status":"not_resolved"};continue
        ids,local=np.unique(ff.ravel(),return_inverse=True)
        pm=bpy.data.meshes.new("P404_"+name);pm.from_pydata(P[ids].tolist(),[],local.reshape(-1,3).tolist());pm.update()
        ob=bpy.data.objects.new("Character_hair_"+name,pm);scene.collection.objects.link(ob)
        for m in old_materials.get(name,[]):pm.materials.append(m)
        if not pm.materials:pm.materials.append(material("P404 "+name,(.30,.32,.36)))
        for p in pm.polygons:p.use_smooth=True
        pm.normals_split_custom_set_from_vertices(normals[ids].tolist())
        uv=pm.uv_layers.new(name="P404 longitudinal flow")
        for loop in pm.loops:
            p=P[ids[loop.vertex_index]];uv.data[loop.index].uv=((math.atan2(p[1],p[0])/(2*math.pi)+.5)%1,p[2])
        ob.hide_render=True;ob.hide_set(True);parts.append(ob);mapping[ob]=ids
        A["parts"][name]={"vertices":len(pm.vertices),"faces":len(pm.polygons)}
    assert sum(len(o.data.polygons) for o in parts)==len(F)
    final_masks,final_scores=measure()
    A["final_iou"]=final_scores;A["target_met_observed"]=all(x>=.95 for x in final_scores.values())
    A["final_exposed_ear_coverage_error"]=ear_score(final_masks)
    A["final_neutral_penetration_fraction"]=sculpt.penetration(best_mesh)
    A["seam_max_error"]=max(float(np.max(np.linalg.norm(coords(ob.data)-P[ids],axis=1))) for ob,ids in mapping.items())
    A["quality_pass"]=False;A["releaseApproved"]=False
    montage([(overlay(base_masks,n),n+" before %.2f%%"%(base[n]*100)) for n in views]+[(overlay(final_masks,n),n+" after %.2f%%"%(final_scores[n]*100)) for n in views],"overlay_before_after.jpg",cols=5,cell=320)
    save()
    # Full rotations in both planes. Vertical beyond 90 deg intentionally
    # views the head from the back; top/bottom are not source comparisons.
    hair.hide_render=True;hair.hide_set(True)
    for o in parts:o.hide_render=False;o.hide_set(False)
    pics=[]
    for a0 in range(0,360,30):pics.append((render(O/("horizontal_%03d.jpg"%a0),a0,0),"Horizontal %d deg"%a0))
    montage(pics,"horizontal_360_review.jpg",cols=4,cell=320)
    pics=[]
    for e in range(0,360,30):
        ee=e if e<=180 else e-360
        pics.append((render(O/("vertical_%03d.jpg"%e),0,ee),"Vertical %d deg (inferred)"%e))
    montage(pics,"vertical_360_review.jpg",cols=4,cell=320)
    A["rotation_review"]={"horizontal_step_degrees":30,"vertical_step_degrees":30,"horizontal_frames":12,"vertical_frames":12,"inferred_views_no_iou":True}
    bpy.ops.object.select_all(action="DESELECT")
    for ob in scene.objects:
        if ob.type=="MESH" and ob.name.startswith("Character_"):ob.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str((O/"P404_hair_parts_REVIEW.blend").resolve()),copy=True,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/"P404_hair_parts_REVIEW.glb").resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=False)
    A["status"]="diagnostic_complete";A["not_validated"]=["unobserved view identity","final texture","sway","continuous collision","closed removable parts","fine individual strand geometry"]
    save()
try:main()
except Exception as e:
    A["status"]="failure";A["error"]=str(e);save();traceback.print_exc();raise
