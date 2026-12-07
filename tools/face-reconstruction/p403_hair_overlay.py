"""P403: regress exact P402 assembled geometry against original registered
source masks. One shared vertex solution, then propagate to all part seams.
95% target applies to observed source directions only."""
import bpy, math, os, json, runpy, hashlib, tempfile, subprocess, time, traceback
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p403");O.mkdir(parents=True,exist_ok=True)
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
    candidates=list(Path("restored_p402").rglob("P402_hair_parts_REVIEW.blend"))
    assert len(candidates)==1,candidates
    A["source_sha256"]=pre["sha256"];A["p402_checkpoint_sha256"]=hashlib.sha256(candidates[0].read_bytes()).hexdigest()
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
    white=material("P403 mask white",(1,1,1));black=material("P403 mask black",(0,0,0))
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
    # Shared adjacency smooths corrections along the assembled hair, never
    # independently on two sides of a seam.
    E=np.array([tuple(e.vertices) for e in hair.data.edges],int);a,b=np.concatenate([E,E[:,::-1]],axis=0).T
    degree=np.maximum(1,np.bincount(a,minlength=len(P)))[:,None]
    orig_len=np.linalg.norm(start[E[:,0]]-start[E[:,1]],axis=1)
    def relax(d,n=4):
        for _ in range(n):
            avg=np.zeros_like(d);np.add.at(avg,a,d[b]);d=.55*d+.45*avg/degree
        return d
    # Neutral actual head skin envelope. Sample every changed vertex
    # against original signed penetration rather than allow deeper overlap.
    skinV=[skin.matrix_world@q.co for q in skin.data.vertices]
    sk=BVHTree.FromPolygons(skinV,[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    def clearance(p):
        h,no,_,dist=sk.find_nearest(Vector(p))
        return float((Vector(p)-h).dot(no)) if h is not None and dist<.065 else .065
    prior_clear=np.array([clearance(q) for q in P])
    # Pin scalp contacts and protect thin root/ear boundaries. Internal
    # holes and unobserved angles are not treated as known source truth.
    anchor=np.clip((prior_clear+.001)/.018,0,1)
    baseline_bad=float((prior_clear<-.001).mean())
    A["baseline_neutral_penetration_fraction"]=baseline_bad
    deadline=time.monotonic()+float(os.environ.get("P403_FIT_SECONDS","540"))
    def proposal(p,g):
        acc=np.zeros_like(p);wt=np.zeros(len(p))
        for n,v in views.items():
            angle=math.radians(v["a"]);ax=np.array([math.cos(angle),math.sin(angle),0.]);dr=np.array([math.sin(angle),-math.cos(angle),0.])
            x=256+(p@ax)*512/1.24;y=256+(.5-p[:,2])*512/1.24
            ix=np.clip(np.rint(x).astype(int),0,511);iy=np.clip(np.rint(y).astype(int),0,511)
            depth=np.full(512*512,-10.,np.float32);dep=p@dr
            np.maximum.at(depth,iy*512+ix,dep)
            depth=ndi.maximum_filter(depth.reshape(512,512),size=5)
            visible=np.exp(-np.maximum(0,depth[iy,ix]-dep)/.035)
            sd=ndi.gaussian_filter(signed(refs[n]),1.2);gy,gx=np.gradient(sd)
            edge=ndi.map_coordinates(signed(g[n]),[y,x],order=1,mode="nearest")
            err=ndi.map_coordinates(sd,[y,x],order=1,mode="nearest")
            # Pull rendered boundary toward missing target regions as well
            # as removing excess: nearest reference boundary is signed.
            missing=refs[n]&~g[n]
            md=ndi.distance_transform_edt(~missing)
            # For a current boundary inside target, seek missing pixels
            # nearby; otherwise use signed target contour.
            w=np.exp(-.5*(edge/6.)**2)*visible*(abs(err)<55)
            w*=((x>1)&(x<510)&(y>1)&(y<510))
            dx=ndi.map_coordinates(gx,[y,x],order=1,mode="nearest");dy=ndi.map_coordinates(gy,[y,x],order=1,mode="nearest")
            d=np.clip(err,-14,14)*1.24/512
            delta=(-dx[:,None]*ax+dy[:,None]*np.array([0.,0.,1.]))*d[:,None]
            acc+=delta*w[:,None];wt+=w
        d=acc/np.maximum(.7,wt)[:,None];d=relax(d,5)*anchor[:,None]
        return d*np.minimum(1,.023/np.maximum(1e-9,np.linalg.norm(d,axis=1)))[:,None]
    accepted=0;plateau=0
    for it in range(1,201):
        if min(score.values())>=.95 or time.monotonic()>deadline or plateau>=4:break
        D=proposal(P,got)
        if np.max(np.linalg.norm(D,axis=1))<1e-5:break
        strength=(1.,.55,1.45,.30)[plateau%4]
        Q=P+D*strength
        # Total movement is limited to 0.12 head units; prevent folds and
        # preserve all original shared seams. Backtrack on skin intrusion.
        delta=Q-start;Q=start+delta*np.minimum(1,.12/np.maximum(1e-9,np.linalg.norm(delta,axis=1)))[:,None]
        for j in np.flatnonzero(np.linalg.norm(Q-P,axis=1)>.00015):
            for alpha in (1.,.5,.25,0.):
                q=P[j]+(Q[j]-P[j])*alpha
                if clearance(q)>=min(prior_clear[j],-.001)-.00015:
                    Q[j]=q;break
            else:Q[j]=P[j]
        lengths=np.linalg.norm(Q[E[:,0]]-Q[E[:,1]],axis=1)
        ratio=lengths/np.maximum(orig_len,1e-8)
        strain=float(np.quantile(abs(np.log(np.maximum(ratio,1e-5))),.95))
        if strain>.65:
            plateau+=1;A["trials"].append({"iteration":it,"accepted":False,"reason":"edge strain","strain_p95":strain});save();continue
        setv(hair.data,Q);bpy.context.view_layer.update()
        try:
            ng,ns=measure();ne=ear_score(ng)
            improvement=sum(ns.values())-sum(score.values())
            valid=all(ns[n]>=max(base[n],score[n])-.0015 for n in score) and improvement>.0005 and all(ne[n]<=base_ear[n]+.002 for n in ne)
            A["trials"].append({"iteration":it,"strength":strength,"before":dict(score),"after":ns,"ear_error":ne,"strain_p95":strain,"accepted":bool(valid)})
            if valid:
                P=Q;got=ng;score=ns;accepted+=1;plateau=0
                # Persist accepted shared geometry, including exact part mappings.
                np.savez_compressed(O/"accepted_shared_vertices.npz",vertices=P)
            else:plateau+=1
        finally:
            setv(hair.data,P);bpy.context.view_layer.update()
        A["current_iou"]=score;A["accepted_iterations"]=accepted;save()
        print("P403 fit",it,score,"accepted",accepted,"plateau",plateau,flush=True)
    A["stop_reason"]="target_95" if min(score.values())>=.95 else "plateau" if plateau>=4 else "time_budget_or_zero_displacement"
    # Recompute normals once across full surface, then assign same
    # coordinates AND normals to each separate part. Seam cannot drift.
    setv(hair.data,P)
    for p in hair.data.polygons:p.use_smooth=True
    hair.data.update();normals=np.array([tuple(v.normal) for v in hair.data.vertices])
    for ob,ids in mapping.items():
        setv(ob.data,P[ids]);ob.data.normals_split_custom_set_from_vertices(normals[ids].tolist())
    # Independent repeat of measured views on the retained final mesh.
    final_masks,final_scores=measure()
    A["final_iou"]=final_scores;A["target_met_observed"]=all(x>=.95 for x in final_scores.values())
    A["final_exposed_ear_coverage_error"]=ear_score(final_masks)
    A["final_neutral_penetration_fraction"]=float(np.mean([clearance(q)<-.001 for q in P]))
    A["seam_max_error"]=max(float(np.max(np.linalg.norm(coords(ob.data)-P[ids],axis=1))) for ob,ids in mapping.items())
    A["quality_pass"]=False;A["releaseApproved"]=False
    montage([(overlay(base_masks,n),n+" before %.2f%%"%(base[n]*100)) for n in views]+[(overlay(final_masks,n),n+" after %.2f%%"%(final_scores[n]*100)) for n in views],"overlay_before_after.jpg",cols=5,cell=320)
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
    bpy.ops.wm.save_as_mainfile(filepath=str((O/"P403_hair_parts_REVIEW.blend").resolve()),copy=True,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/"P403_hair_parts_REVIEW.glb").resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=False)
    A["status"]="diagnostic_complete";A["not_validated"]=["unobserved view identity","final texture","sway","continuous collision","closed removable parts"]
    save()
try:main()
except Exception as e:
    A["status"]="failure";A["error"]=str(e);save();traceback.print_exc();raise
