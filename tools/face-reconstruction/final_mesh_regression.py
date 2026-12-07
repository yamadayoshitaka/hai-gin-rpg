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


def coords(data):
    out=np.empty(len(data)*3,np.float32);data.foreach_get("co",out);return out.reshape(-1,3).astype(float)
def setcoords(data,P):
    data.foreach_set("co",np.asarray(P,np.float32).ravel())
def iou(g,t):return float((g&t).sum()/max(1,(g|t).sum()))
def signed(m):return ndi.distance_transform_edt(~m)-ndi.distance_transform_edt(m)
def diag(g,t):
    rgb=np.zeros((*t.shape,3),np.uint8);rgb[g&t]=[70,220,140];rgb[t&~g]=[240,70,70];rgb[g&~t]=[70,140,245]
    return Image.fromarray(rgb)
def polygon(points):
    im=Image.new("L",(512,512));ImageDraw.Draw(im).polygon([(float(256+x*512/1.24),float(256+(.5-z)*512/1.24)) for x,z in points],fill=255)
    return np.asarray(im)>127
def graph(ob):
    e=np.array([tuple(x.vertices) for x in ob.data.edges],int)
    a,b=np.concatenate((e,e[:,::-1]),axis=0).T
    return e,a,b,np.maximum(1,np.bincount(a,minlength=len(ob.data.vertices)))[:,None]
def smooth(delta,g,iterations=3):
    _,a,b,deg=g
    for _ in range(iterations):
        mean=np.zeros_like(delta);np.add.at(mean,a,delta[b]);delta=.60*delta+.40*mean/deg
    return delta
def bound(delta,maxd):
    return delta*np.minimum(1,maxd/np.maximum(1e-9,np.linalg.norm(delta,axis=1)))[:,None]
def project(P,angle):
    a=math.radians(angle);axis=np.array([math.cos(a),math.sin(a),0.])
    return 256+(P@axis)*512/1.24,256+(.5-P[:,2])*512/1.24,axis
def residual(P,got,ref,angle=0,band=7.,step=7.):
    x,y,axis=project(P,angle);xy=[y,x]
    ds=signed(ref);gy,gx=np.gradient(ndi.gaussian_filter(ds,1.))
    err=ndi.map_coordinates(ds,xy,order=1,mode="nearest")
    edge=ndi.map_coordinates(signed(got),xy,order=1,mode="nearest")
    w=np.exp(-.5*(edge/band)**2)*(abs(err)>0.6)*(abs(err)<45)
    w*=((x>1)&(x<510)&(y>1)&(y<510))
    dx=ndi.map_coordinates(gx,xy,order=1,mode="nearest");dy=ndi.map_coordinates(gy,xy,order=1,mode="nearest")
    d=np.clip(err,-step,step)*1.24/512
    return ((-dx[:,None]*axis+dy[:,None]*np.array([0,0,1.]))*d[:,None])*w[:,None],w

def main():
    import hashlib
    global A
    A=json.loads((O/"audit.json").read_text());assert A["revision"]=="P398" and not A["releaseApproved"]
    assert A["stages"].get("full_inspection_completed")=="done","requires completed FULL baseline"
    pre=json.loads(Path("work/p397_input/input_audit.json").read_text())
    assert hashlib.sha256(Path(os.environ["FACE_SHEET"]).read_bytes()).hexdigest()==pre["sha256"],"source changed"
    candidate=O/"complete_candidate_INCOMPLETE.blend";glb=O/"complete_candidate_INCOMPLETE.glb"
    assert candidate.is_file() and glb.is_file()
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py")
    bpy.ops.wm.open_mainfile(filepath=str(candidate.resolve()))
    p391=runpy.run_path("tools/face-reconstruction/p391_quality.py")
    D=json.loads((O/"action_source_landmarks.json").read_text())
    views={}
    for n,a in src["ANGLES"].items():
        q=src["prepare"](Image.open(N/("bald_"+n+".png")),"bald")
        views[n]={"q":q,"a":a,"h":q["bottom"]-q["top"],"cx":float(np.median(q["center"][145:365]))}
    front=views["front"];lm=np.array(D["bald_front"]["points"],float)
    target=np.column_stack(((lm[:,0]-front["cx"])/front["h"],1-(lm[:,1]-front["q"]["top"])/front["h"]))
    scene=bpy.context.scene;cam=scene.camera
    skin=bpy.data.objects["Character_skin_continuous"]
    hair_parts=[ob for ob in scene.objects if ob.type=="MESH" and ob.name.startswith("Character_hair_")]
    assert len(hair_parts)>=15
    anim=[ob for ob in scene.objects if ob.type=="MESH" and ob.data.shape_keys and ob not in hair_parts]
    keys=skin.data.shape_keys.key_blocks;assert all(n in keys for n in ("blink","blink_L","blink_R","A","I","U","E","O","M"))
    rig=bpy.data.objects.get("Character_hair_rig");assert rig is not None
    actions={"joy":"expr_joy","anger":"expr_anger","sadness":"expr_sadness","fun":"expr_fun","surprise":"expr_surprise","confusion":"expr_confusion","shy":"expr_shy","resolve":"expr_resolve",**{k:"viseme_"+k for k in "AIUEO"}}
    previous_checks=dict(A.get("checks",{}));previous_errors=A.get("errors",[])
    A["stages"].pop("final_regression_completed",None)
    A["errors"]=[];A["checks"]=dict(previous_checks);A["quality_pass"]=False;A["releaseApproved"]=False
    A["status"]="regression_in_progress"
    R={"source_run":os.environ["RESUME_RUN"],"checkpoint_sha256":hashlib.sha256(glb.read_bytes()).hexdigest(),"target_iou":.90,"baseline_checks":previous_checks,"prior_errors":previous_errors,"trials":[],"accepted":[],"skipped_or_unverified":[]}
    A.setdefault("regression_history",[]).append({k:v for k,v in A.get("final_mesh_regression",{}).items() if k in ("source_run","accepted","elapsed_seconds","remaining_failed_gates","last_saved_glb_sha256")})
    A["final_mesh_regression"]=R
    # The budget reserves time for exports and artifact uploads. No failed
    # score is treated as an exception; no acceptance based on a proxy alone.
    deadline=time.monotonic()+float(os.environ.get("REGRESSION_SECONDS","1080"))
    def budget():return time.monotonic()<deadline
    scene.frame_set(1)
    bindings=[]
    for ob in scene.objects:
        if ob.type=="MESH":ob.hide_render=False
        for block in [ob]+([ob.data.shape_keys] if ob.type=="MESH" and ob.data.shape_keys else []):
            ad=block.animation_data
            if ad is not None and ad.action is not None:
                bindings.append((ad,ad.action));ad.action=None
    def pose(weights={}):
        for ob in anim:
            for k in list(ob.data.shape_keys.key_blocks)[1:]:k.value=float(weights.get(k.name,0.))
        bpy.context.view_layer.update()
    pose()
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard";scene.display.shading.background_type="WORLD";scene.world.color=(.13,.13,.13)
    bpy.context.preferences.filepaths.save_version=0
    def render(name,a=0,e=0,kind="TEXTURE",flat=False,center=(0,0,.5),zoom=1.24):
        output=(O/name).resolve()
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
                        return Image.open(output).copy()
                except Exception as exc:print("retry",exc,flush=True)
        raise RuntimeError("render failed: "+name)


    white=material("Final regression mask white",(1,1,1));black=material("Final regression mask black",(0,0,0))
    counter=0
    def mask(tag,prefix,angle=0,isolated=False,exclude_ribbon=False):
        nonlocal counter
        counter+=1;stored={};world=tuple(scene.world.color);hidden={ob:ob.hide_render for ob in scene.objects if ob.type=="MESH"}
        try:
            for ob in hidden:
                selected=ob.name.startswith(prefix) and not(exclude_ribbon and ob.name.endswith("_ribbon"))
                ob.hide_render=hidden[ob] or (isolated and not selected)
                if ob.hide_render:continue
                stored[ob]=list(ob.data.materials)
                for i in range(len(ob.data.materials)):ob.data.materials[i]=white if selected else black
            scene.world.color=(0,0,0)
            im=render("reg_%04d_%s.png"%(counter,tag),angle,kind="MATERIAL",flat=True)
            return np.asarray(im.convert("RGB")).max(axis=2)>127
        finally:
            scene.world.color=world
            for ob,ms in stored.items():
                for i,m in enumerate(ms):ob.data.materials[i]=m
            for ob,v in hidden.items():ob.hide_render=v
    eye_prefix=("Character_eye_",);oral_prefix=("Character_oral_","Character_teeth_","Character_tongue")
    def hidehair(v):
        for ob in hair_parts:ob.hide_render=v
    def snap(ob):
        return {k.name:coords(k.data) for k in ob.data.shape_keys.key_blocks} if ob.data.shape_keys else {"Basis":coords(ob.data.vertices)}
    def put(ob,S):
        if ob.data.shape_keys:
            for k,P in S.items():setcoords(ob.data.shape_keys.key_blocks[k].data,P)
        else:setcoords(ob.data.vertices,S["Basis"])
        ob.data.update()
    def local_transform(ob,P,d):
        M=np.array(ob.matrix_world,float)
        return P@M[:3,:3].T+M[:3,3], d@np.linalg.inv(M[:3,:3]).T
    def world(ob,P):
        M=np.array(ob.matrix_world,float);return P@M[:3,:3].T+M[:3,3]
    def local_delta(ob,d):return d@np.linalg.inv(np.array(ob.matrix_world,float)[:3,:3]).T
    graphs={ob:graph(ob) for ob in [skin]+hair_parts}
    lip_objects=[ob for ob in anim if ob==skin or "inner_lip" in ob.name]
    for ob in lip_objects:
        if ob not in graphs:graphs[ob]=graph(ob)
    def strain(ob,before,after):
        e=graphs[ob][0];l=np.linalg.norm(before[e[:,0]]-before[e[:,1]],axis=1);t=np.linalg.norm(after[e[:,0]]-after[e[:,1]],axis=1);use=l>1e-5
        return float(np.quantile(abs(np.log(np.maximum(t[use],1e-6)/l[use])),.95))
    def record(component,it,old,new,accepted,why,**extra):
        R["trials"].append(dict(component=component,iteration=it,before=old,after=new,accepted=bool(accepted),reason=why,**extra))
        if accepted:R["accepted"].append(component)
        save();print("REGRESSION",component,it,old,new,accepted,why,flush=True)
    def checkpoint(label):
        # Restore all original actions before saving the changed candidate.
        # Export only on accepted changes, not on each trial.
        pose();hidehair(False)
        for ad,action in bindings:ad.action=action
        scene.frame_set(1)
        bpy.ops.object.select_all(action="DESELECT")
        for ob in scene.objects:
            if ob.type in ("MESH","ARMATURE") and ob.name.startswith("Character_"):ob.select_set(True)
        tmp=O/"regression_checkpoint.blend";tmpg=O/"regression_checkpoint.glb"
        bpy.ops.wm.save_as_mainfile(filepath=str(tmp.resolve()),copy=True,compress=True)
        bpy.ops.export_scene.gltf(filepath=str(tmpg.resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=True)
        assert tmp.stat().st_size>0 and tmpg.stat().st_size>20
        os.replace(tmp,candidate);os.replace(tmpg,glb)
        for ad,_ in bindings:ad.action=None
        pose()
        R["last_saved_component"]=label;R["last_saved_glb_sha256"]=hashlib.sha256(glb.read_bytes()).hexdigest();save()
    # Eye reference exactly matches the FULL test's landmark projection.
    left=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]
    right=[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]
    eye_ref=polygon(target[left])|polygon(target[right])
    y,x=np.indices((512,512));split={"L":x<256,"R":x>=256}
    def eye_score(g):return {n:iou(g&s,eye_ref&s) for n,s in split.items()}
    def safe_scores(a,b,tol=.001):return all(b[k]>=a[k]-tol for k in a)
    def delta_aperture(ob,P,got,ref,maxd=.012,angle=0):
        wp=world(ob,P);d,_=residual(wp,got,ref,angle,band=6.,step=7.)
        # Limit to the visible anterior skin, with a smooth surrounding
        # support; the back of the head, neck, and ear are untouched.
        d*=np.clip((.045-wp[:,1])/.065,0,1)[:,None]
        return bound(smooth(local_delta(ob,d),graphs[ob]),maxd)
    # Column-wise aperture contour correspondence. Moving the actual
    # upper/lower lip or eyelid in the image plane (not resizing the eye
    # or teeth) expands missing aperture and closes excess independently.
    def aperture_columns(ob,P,got,ref,maxd=.007):
        W=world(ob,P);px,py,_=project(W,0);d=np.zeros_like(W)
        # Separate left and right apertures when present.
        lab,count=ndi.label(ref)
        for index in range(1,count+1):
            r=lab==index
            if r.sum()<12:continue
            xs=np.flatnonzero(r.any(axis=0));lo=int(xs[0]);hi=int(xs[-1])
            g=got.copy();g[:,:max(0,lo-9)]=False;g[:,min(512,hi+10):]=False
            ys=np.flatnonzero(r.any(axis=1));g[:max(0,int(ys[0])-12),:]=False;g[min(512,int(ys[-1])+13):,:]=False
            gx=np.flatnonzero(g.any(axis=0))
            if len(gx)<3:continue
            def edges(m,cols):
                return np.array([np.flatnonzero(m[:,c])[[0,-1]] for c in cols],float)
            re=edges(r,xs);ge=edges(g,gx)
            top=np.interp(px,gx,ge[:,0]);bot=np.interp(px,gx,ge[:,1])
            rt=np.interp(px,xs,re[:,0]);rb=np.interp(px,xs,re[:,1])
            span=max(3.,float(hi-lo))
            hor=np.exp(-.5*((px-np.clip(px,lo,hi))/5.)**2)
            # Soft support around actual rendered aperture edges.
            wt=np.exp(-.5*((py-top)/4.)**2)*hor
            wb=np.exp(-.5*((py-bot)/4.)**2)*hor
            vz=-(wt*(rt-top)+wb*(rb-bot))/np.maximum(1.,wt+wb)*1.24/512
            d[:,2]+=vz
            # Align the canthi / mouth corners without translating the head.
            mid=(lo+hi)*.5;gm=(gx[0]+gx[-1])*.5
            dy=np.minimum(abs(py-top),abs(py-bot))
            corner=np.exp(-.5*(dy/5.)**2)*hor
            shift=np.clip(mid-gm+(px-gm)*(span/max(3.,gx[-1]-gx[0])-1.),-5.,5.)
            d[:,0]+=shift*corner*1.24/512*.55
        d*=np.clip((.035-W[:,1])/.065,0,1)[:,None]
        return bound(smooth(local_delta(ob,d),graphs[ob],2),maxd)
    hidehair(True);pose()
    got=mask("eye_neutral",eye_prefix);score=eye_score(got);start_score=dict(score);start_eye=got.copy()
    before_skin=snap(skin)
    # Once a previous pass has fitted neutral eyes, optimize closure
    # first rather than repeatedly invalidating the accepted eye shape.
    freeze_neutral=os.environ.get("FREEZE_NEUTRAL_EYES","0")=="1"
    for it in range(1,5):
        if freeze_neutral or min(score.values())>=.90 or not budget():break
        old=snap(skin);d=aperture_columns(skin,old["Basis"],got,eye_ref,maxd=.006)
        best=None
        for strength in (.18,.38,.72,1.):
            cand={k:P+d*strength for k,P in old.items()}
            st=strain(skin,old["Basis"],cand["Basis"])
            if st>.08:
                record("eye_aperture",it,score,score,False,"strain guard before render",strength=strength,strain=st);continue
            put(skin,cand);pose();g=mask("eye_trial",eye_prefix);v=eye_score(g)
            ok=safe_scores(score,v) and sum(v.values())>sum(score.values())+.001
            record("eye_aperture",it,score,v,ok,"actual bilateral rendered IoU",strength=strength)
            if ok and (best is None or sum(v.values())>sum(best[1].values())):best=(g,v,cand)
            put(skin,old)
        if best is None:break
        got,score,cand=best;put(skin,cand)
    # Guard global bald silhouette before accepting any neutral mesh edit.
    def bald_iou():
        pose();hidehair(True);out={}
        for n,v in views.items():
            k=1.24*v["h"]/512;af=(k,0,v["cx"]-k*256,0,k,v["q"]["top"]+v["h"]/2-k*256)
            t=np.asarray(Image.fromarray(v["q"]["mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
            g=mask("bald_guard_"+n,("Character_",),v["a"]);out[n]=iou(g,t)
        return out
    if sum(score.values())>sum(start_score.values())+.001:
        guard=bald_iou();oldb={n:v["iou"] for n,v in A["actual_bald_silhouettes"].items()}
        if not safe_scores(oldb,guard,.005) or min(guard.values())<.90:
            put(skin,before_skin);score=start_score;got=start_eye
            record("eye_global_guard",0,oldb,guard,False,"rollback: head silhouette guard")
        else:
            for n,v in guard.items():A["actual_bald_silhouettes"][n]["iou"]=v
            A["checks"]["all_bald_iou_90"]=min(guard.values())>=.90
    A["eye_aperture"]={n:{"visible_iou":score[n],"actual_area_px":int((got&s).sum()),"reference_area_px":int((eye_ref&s).sum())} for n,s in split.items()}
    A["checks"]["eye_aperture_90"]=min(score.values())>=.90
    montage([(diag(start_eye,eye_ref),"eyes BEFORE"),(diag(got,eye_ref),"eyes AFTER")],"regression_eye_review.jpg",cols=2,cell=512)
    # Winks and bilateral blink: actual residual aperture determines
    # whether a stronger existing closure arc is retained.
    neutral=got;neutral_px=max(1,int(neutral.sum()))
    def blink_measure():
        out={};imgs={}
        for n in ("blink_L","blink_R","blink"):
            pose({n:1});m=mask(n,eye_prefix);imgs[n]=m
            side=split[n[-1]] if n!="blink" else np.ones_like(m,bool)
            out[n]=float((m&side).sum()/max(1,(neutral&side).sum()))
        pose();return out,imgs
    blink0,bimg0=blink_measure();blink=blink0;bi=bimg0
    for it in range(1,4):
        if max(blink.values())<=.05 or not budget():break
        base=snap(skin);best=None
        for strength in (1.06,1.12,1.22,1.38):
            cand={k:v.copy() for k,v in base.items()}
            for n in ("blink_L","blink_R"):
                if blink[n]<=.05:continue
                delta=base[n]-base["Basis"]
                cand[n]=base["Basis"]+bound(delta*strength,.075)
                # New proposal: residual-guided closure only where actual
                # open pixels remain. Move upper/lower lid toward the
                # measured closure arc and advance locally over the globe.
                P=world(skin,cand[n]);px,py,_=project(P,0)
                rem=bi[n]&split[n[-1]]
                if rem.any():
                    cols=np.flatnonzero(rem.any(axis=0))
                    top=np.array([np.flatnonzero(rem[:,i])[0] for i in cols])
                    bot=np.array([np.flatnonzero(rem[:,i])[-1] for i in cols])
                    t=np.interp(px,cols,top);bb=np.interp(px,cols,bot)
                    mid=(t+bb)*.5
                    taper=np.exp(-.5*((px-np.clip(px,cols[0],cols[-1]))/4.)**2)
                    taper*=np.clip((.035-P[:,1])/.065,0,1)
                    edge=np.exp(-.5*(np.minimum(abs(py-t),abs(py-bb))/3.5)**2)*taper
                    d=np.zeros_like(P);d[:,2]=(py-mid)*1.24/512*edge*.6
                    d[:,1]=-.0025*edge
                    cand[n]+=bound(smooth(local_delta(skin,d),graphs[skin],2),.0045)
            cand["blink"]=cand["blink_L"]+cand["blink_R"]-base["Basis"]
            if strain(skin,base["blink"],cand["blink"])>.10:continue
            put(skin,cand);v,imgs=blink_measure()
            ok=all(v[n]<=blink[n]+.002 for n in v) and sum(v.values())<sum(blink.values())-.002
            record("blink",it,blink,v,ok,"actual visible eye pixels, including separate winks",strength=strength)
            if ok and (best is None or sum(v.values())<sum(best[0].values())):best=(v,imgs,cand)
            put(skin,base)
        if best is None:break
        blink,bi,cand=best;put(skin,cand)
    A["blink_metrics"]={n:{"remaining_ratio_target_side":v,"remaining_ratio":v,"visible_eye_px":int(bi[n].sum()),"neutral_visible_eye_px":neutral_px} for n,v in blink.items()}
    A["checks"]["blink_both_render_closed"]=blink["blink"]<=.05
    A["checks"]["individual_wink_closed"]=max(blink["blink_L"],blink["blink_R"])<=.05
    montage([(Image.fromarray(np.uint8(bimg0[n])*255),n+" BEFORE") for n in blink]+[(Image.fromarray(np.uint8(bi[n])*255),n+" AFTER") for n in blink],"regression_blink_review.jpg",cols=3,cell=400)
    # Vowels: optimize actual visible oral pixels against each source polygon.
    mouth_metrics={};mouth_reviews=[];pose()
    for name in "AIUEO":
        ref=polygon(np.asarray(A["mouth_targets"][name]["inner_polygon"]))
        pose({name:1});g=mask("vowel_"+name,oral_prefix);score0=iou(g,ref);score=score0;first=g.copy()
        for it in range(1,5):
            if score>=.90 or not budget():break
            old={ob:snap(ob) for ob in lip_objects if name in ob.data.shape_keys.key_blocks}
            ds={ob:aperture_columns(ob,S[name],g,ref,maxd=.006) for ob,S in old.items()}
            best=None
            for strength in (.18,.38,.72,1.):
                cands={}
                for ob,S in old.items():
                    P=S[name]+strength*ds[ob];cands[ob]=P
                st=max((strain(ob,old[ob][name],P) for ob,P in cands.items()),default=0.)
                if st>.09:
                    record("viseme_"+name,it,score,score,False,"strain guard before render",strength=strength,strain=st);continue
                for ob,P in cands.items():setcoords(ob.data.shape_keys.key_blocks[name].data,P);ob.data.update()
                pose({name:1});ng=mask("vowel_trial_"+name,oral_prefix);v=iou(ng,ref)
                ok=v>score+.001
                record("viseme_"+name,it,score,v,ok,"actual mouth aperture IoU",strength=strength)
                if ok and (best is None or v>best[0]):best=(v,ng,cands)
                for ob,S in old.items():put(ob,S)
            if best is None:break
            score,g,cands=best
            for ob,P in cands.items():setcoords(ob.data.shape_keys.key_blocks[name].data,P);ob.data.update()
        mouth_metrics[name]={"visible_mouth_iou":score,"actual_open_pixels":int(g.sum()),"source_open_pixels":int(ref.sum()),"baseline_iou":score0}
        mouth_reviews.extend([(diag(first,ref),name+" BEFORE %.1f%%"%(score0*100)),(diag(g,ref),name+" AFTER %.1f%%"%(score*100))]);pose()
    A["mouth_aperture"]=mouth_metrics;A["checks"]["mouth_aperture_90"]=all(v["visible_mouth_iou"]>=.90 for v in mouth_metrics.values())
    montage(mouth_reviews,"regression_mouth_review.jpg",cols=2,cell=420)
    # Fit expression-specific blink cancellation to the evaluated eye
    # region. Retain the underlying expression and independently fitted
    # vowel. Use actual combined rendered eye/closed-mouth scores.
    hidehair(False);pose()
    blink_neutral=mask("combined_neutral_eye",eye_prefix)
    base_eye=max(1,int(blink_neutral.sum()))
    for emo in ("joy","anger","sadness","fun"):
        if not budget():break
        n="blink_fix_"+emo
        if n not in keys or emo not in keys:continue
        state={emo:1,"A":1,"blink":1,n:1,"blink_fix_A":1}
        pose(state);orig=mask("combined_blink_"+emo,eye_prefix);score=float(orig.sum()/base_eye)
        if score<=.05:continue
        base=snap(skin);P=base["Basis"];W=world(skin,P)
        eye_centers=[target[left].mean(axis=0),target[right].mean(axis=0)]
        weight=np.maximum.reduce([np.exp(-.5*((W[:,0]-c[0])/.045)**2-.5*((W[:,2]-c[1])/.035)**2) for c in eye_centers])
        weight*=np.clip((.04-W[:,1])/.06,0,1)
        want=-(base[emo]-P)*weight[:,None]
        best=None
        for strength in (.35,.7,1.):
            trial=base[n]*(1-strength)+(P+want)*strength
            setcoords(keys[n].data,trial);skin.data.update();pose(state)
            ng=mask("combined_blink_trial_"+emo,eye_prefix);v=float(ng.sum()/base_eye)
            ok=v<score-.002 and strain(skin,base[n],trial)<=.08
            record("combined_blink_"+emo,1,score,v,ok,"expression-specific closure residual",strength=strength)
            if ok and (best is None or v<best[0]):best=(v,trial.copy())
            setcoords(keys[n].data,base[n]);skin.data.update()
        if best is not None:setcoords(keys[n].data,best[1]);skin.data.update()
        pose()
    # Recheck combined closure on the changed shape keys, not cached images.
    hidehair(False);pose()
    combined=p391["pose_metrics"](skin,{k.name:None for k in keys if k.name!="Basis"},O,scene,render,montage,material,N,actions,D)
    A["combined_pose_audit"]=combined
    A["checks"]["combined_closure"]=all(v["closed_eye_ratio"]<=.05 and v["closed_mouth_visible_pixels"]<=v["neutral_mouth_pixels"]+5 for v in combined["poses"].values())
    # Reuse full assembly's actual speech test without running its main.
    import ast
    srcpath=Path("tools/face-reconstruction/p398_full_assembly.py")
    parsed=ast.parse(srcpath.read_text());funcs={n.name:n for n in parsed.body if isinstance(n,ast.FunctionDef)}
    def load_function(n):
        space=dict(globals());exec(compile(ast.Module(body=[funcs[n]],type_ignores=[]),str(srcpath),"exec"),space);return space[n]
    A["speech_quality"]=load_function("speech_pose_review")(skin,scene,render,material,montage,O,{k.name:None for k in keys if k.name!="Basis"})
    A["checks"]["speech_closure"]=A["speech_quality"]["passed_proxy"]
    # A failed geometric or visual test remains unresolved, never promoted
    # merely because a new GLB exists. Neutral facial edits affect skin
    # texture/identity and hair contacts; invalidate old approval proxies.
    A["checks"]["continuous_skin_visual_verified"]=False
    A["checks"]["oral_collision_verified"]=False
    A["checks"]["identity_approved"]=False
    A["checks"]["skin_color_nonregression"]=False
    A["checks"]["hair_collision_proxy_clear"]=False
    A["checks"]["hair_strand_quality_verified"]=False
    A["checks"]["modular_sway_reverified"]=False
    R["skipped_or_unverified"].extend(["native hidden geometry cannot be measured","skin color and continuous surface require post-edit inspection","continuous oral and sway collision not proven"])
    checkpoint("facial_regression")
    # Hair source masks are the exact saved P398 registration, not newly
    # generated images. Optimize the visible and isolated comparisons.
    reg=json.loads((O/"p397_registration.json").read_text());refs={}
    for n,v in views.items():
        hd=reg[n];k=1.24*v["h"]/512;sc=hd["scale"];off=hd["offset"]
        af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-off[1])/sc)
        refs[n]=np.asarray(Image.open(O/("p399_clean_"+n+".png")).convert("L").transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
    def hair_measure():
        pose();hidehair(False);vis={};isol={};scores={}
        for n,v in views.items():
            vis[n]=mask("hair_visible_"+n,("Character_hair_",),v["a"],exclude_ribbon=True)
            isol[n]=mask("hair_isolated_"+n,("Character_hair_",),v["a"],isolated=True,exclude_ribbon=True)
            scores["visible_"+n]=iou(vis[n],refs[n]);scores["isolated_"+n]=iou(isol[n],refs[n])
        return vis,isol,scores
    def ear_scores(vis):
        ret={}
        for n in ("left90","right90"):
            v=views[n];ex=np.asarray(Image.open(O/("p398_ear_"+n+"_exposed.png")).convert("L"))>0
            co=np.asarray(Image.open(O/("p398_ear_"+n+"_covered.png")).convert("L"))>0
            yy,xx=np.indices(ex.shape,dtype=float)
            rx=256+(xx-v["cx"])/v["h"]*512/1.24;ry=256+((yy-v["q"]["top"])/v["h"]-.5)*512/1.24
            got=ndi.map_coordinates(vis[n].astype(float),[ry,rx],order=0,mode="constant",cval=0)>.5
            ret[n]=float(((ex&~got)|(co&got)).sum()/max(1,(ex|co).sum()))
        return ret
    # Same pose envelope is reused for every hair trial. Check actual mesh
    # vertices at neutral/A/joy, excluding only the anchored root region.
    def collision_trees():
        out={}
        for n in ("neutral","A","joy"):
            pose({} if n=="neutral" else {n:1})
            dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
            try:out[n]=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons],all_triangles=False)
            finally:ev.to_mesh_clear()
        pose();return out
    trees=collision_trees()
    movable=[ob for ob in hair_parts if not ob.name.endswith("_ribbon")]
    # Preserve the measured pinna and frontal fringe; only adjust outer
    # crown, rear and lower free-hanging locks in this pass.
    roots={ob:float(np.quantile(coords(ob.data.vertices)[:,2],.90)) for ob in movable}
    def collision_count():
        ret={}
        for ob in movable:
            P=coords(ob.data.vertices);W=world(ob,P)
            selected=np.flatnonzero(P[:,2]<roots[ob]);selected=selected[::max(1,len(selected)//3000)]
            bad=0
            for tree in trees.values():
                for p in W[selected]:
                    vv=Vector(p);hit,no,_,dist=tree.find_nearest(vv)
                    if hit is not None and dist<=.045 and (vv-hit).dot(no)<-.001:bad+=1
            ret[ob.name]=bad
        return ret
    vis,isol,score=hair_measure();initial=dict(score);first={n:vis[n].copy() for n in vis};ear=ear_scores(vis);base_collision=collision_count()
    # Hairline region retains previously accepted frontal shape.
    yy,xx=np.indices((512,512));wx=(xx-256)*1.24/512;zz=.5-(yy-256)*1.24/512
    roi=(abs(wx)<=max(abs(target[234,0]),abs(target[454,0]))*.97)&(zz>=float(np.mean(target[[33,133,263,362],1]))+.015)&(zz<=float(np.max(target[[10,109,338],1]))+.035)
    hairline=iou(vis["front"]&roi,refs["front"]&roi)
    # P400: fresh scalp and locks from source observations, not old vertices.
    regrow=runpy.run_path("tools/face-reconstruction/p400_hair_regrow.py")
    records=json.loads((O/"p394_surface_parts.json").read_text())
    measurements=json.loads((O/"p399_feature_measurements.json").read_text())
    scalp_audit=json.loads((O/"p394_scalp_surface.json").read_text())
    ear_masks={}
    for n in ("left90","right90"):
        v=views[n];k=1.24*v["h"]/512
        af=(k,0,v["cx"]-k*256,0,k,v["q"]["top"]+v["h"]/2-k*256)
        ear_masks[n]=np.asarray(Image.open(O/("p398_ear_"+n+"_exposed.png")).convert("L").transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>0
    generator=regrow["Regrow"](skin,views,refs,reg,measurements,scalp_audit["hairline_z"],trees,ear_masks)
    B={"method":"P400 de novo scalp meridians, root guides and section sweeps","trials":[],"accepted_groups":[],"source_hidden_depth_inferred":True,"unchanged_parts":["braid_left","braid_right","rear_hair_bun","ribbon"]}
    R["hair_regrow"]=B
    initial_ear=dict(ear);initial_hairline=hairline
    # Different topology requires normalized collision measurements, not
    # raw counts from differently sized vertex arrays.
    def clearance_metrics():
        out={}
        dg=bpy.context.evaluated_depsgraph_get()
        for ob in movable:
            W=world(ob,coords(ob.data.vertices));cut=np.quantile(W[:,2],.90)
            ids=np.flatnonzero(W[:,2]<cut);ids=ids[np.linspace(0,len(ids)-1,min(3000,len(ids))).astype(int)] if len(ids) else ids
            bad=0
            for tree in trees.values():
                for p in W[ids]:
                    v=Vector(p);hit,no,_,dist=tree.find_nearest(v)
                    if hit is not None and dist<=.045 and (v-hit).dot(no)<-.001:bad+=1
            out[ob.name]=float(bad/max(1,len(ids)*len(trees)))
        return out
    base_rates=clearance_metrics();initial_rates=dict(base_rates)
    groups=[("scalp_and_rear",("growth_surface","crown_left","crown_right","rear_base")),("nape",("nape",)),("sideburns",("sideburn_left","sideburn_right")),("ear_back",("ear_back_left","ear_back_right")),("ear_cover",("ear_cover_left","ear_cover_right")),("fringe",("fringe_center","fringe_left","fringe_right"))]
    # Recompute a new source-driven shell every phase. Use alternate
    # volume fits when the prior one did not pass. No repeating identical trials.
    phase=int(os.environ.get("PASS_INDEX","1"))
    scales=(.78,1.05) if phase==1 else (.60,1.24) if phase==2 else (.9,1.38)
    lookup={ob.name.removeprefix("Character_hair_"):ob for ob in movable}
    for gi,(group,names) in enumerate(groups):
        if not budget():break
        selected=[(part,lookup[part]) for part in names if part in lookup]
        if not selected:continue
        backups={ob:ob.data for part,ob in selected};best=None
        for strength in scales:
            if not budget():break
            reports={};new={};tag=str(phase)+"_"+group+"_"+str(strength)
            if group=="scalp_and_rear" or generator.shell is None:
                reports["shell"]=generator.build_shell(strength)
            try:
                for part,ob in selected:
                    if part=="growth_surface":new[ob]=generator.shell_mesh(ob,tag)
                    elif part in ("crown_left","crown_right","rear_base"):new[ob]=generator.ribbons(ob,part,tag)
                    else:
                        pair,info=generator.lock(ob,part,records.get(part,{}).get("guide_count",12),strength,tag);reports[part]=info
                        if pair is not None:new[ob]=pair
                if not new:continue
                for ob,(me,t) in new.items():regrow["install"](ob,me,t)
                bpy.context.view_layer.update()
                nv,ni,ns=hair_measure();ne=ear_scores(nv);nh=iou(nv["front"]&roi,refs["front"]&roi);nc=clearance_metrics()
                checks={"view_nonregression":safe_scores(initial,ns,.002) and safe_scores(score,ns,.002),
                        "improvement":sum(ns.values())>sum(score.values())+.002,
                        "ear":safe_scores(initial_ear,ne,.002) and min(ne.values())>=.90,
                        "hairline":nh>=max(hairline,initial_hairline)-.002,
                        "clearance":all(nc[n]<=min(base_rates[n],initial_rates[n])+.0005 for n in nc)}
                ok=all(checks.values())
                B["trials"].append({"group":group,"scale":strength,"reports":reports,"before":dict(score),"after":ns,"ear_before":ear,"ear_after":ne,"hairline_before":hairline,"hairline_after":nh,"clearance_before":base_rates,"clearance_after":nc,"checks":checks,"accepted_candidate":ok,"new_vertices":{ob.name:len(me.vertices) for ob,(me,_) in new.items()}})
                record("regrow_"+group,gi+1,score,ns,ok,"independently generated meshes from skin and original measured masks",strength=strength,guards=checks)
                if ok and (best is None or sum(ns.values())>sum(best[2].values())):
                    if best is not None:
                        for me,_ in best[6].values():
                            if me.users==0:bpy.data.meshes.remove(me)
                    best=(nv,ni,ns,ne,nh,nc,new,reports,generator.shell.copy(),generator.shell_top.copy())
            finally:
                for ob,me in backups.items():ob.data=me
                bpy.context.view_layer.update()
                keep=set(me for me,_ in best[6].values()) if best is not None else set()
                for me,_ in new.values():
                    if me not in keep and me.users==0:bpy.data.meshes.remove(me)
        if best is not None:
            vis,isol,score,ear,hairline,base_rates,new,reports,sh,top=best
            for ob,(me,t) in new.items():regrow["install"](ob,me,t)
            bpy.context.view_layer.update()
            for ob,me in backups.items():
                if me.users==0:bpy.data.meshes.remove(me)
            generator.shell=sh;generator.shell_top=top
            B["accepted_groups"].append({"group":group,"measured_scores":score,"reports":reports})
            save()
        elif group=="scalp_and_rear":
            # Independent guide generation still uses the measured scalp;
            # no old hair vertex positions are used even after rollback.
            generator.shell=None
    roots={ob:float(np.quantile(coords(ob.data.vertices)[:,2],.90)) for ob in movable}
    base_collision=collision_count()
    B["final_sampled_penetration_rates"]=base_rates
    (O/"p400_hair_regrow_audit.json").write_text(json.dumps(B,indent=2))
    A["hair360"]["observed_iou"]={n:score["isolated_"+n] for n in refs}
    A["hair360"]["all_observed_90"]=all(v>=.90 for v in A["hair360"]["observed_iou"].values())
    A["hair_dimension_comparison"]={n:{"visible_mask_iou_proxy":score["visible_"+n]} for n in refs}
    A["checks"]["hair360_observed_90"]=A["hair360"]["all_observed_90"]
    A["checks"]["hair_mask_proxy_90"]=all(score["visible_"+n]>=.90 for n in refs)
    A["checks"]["hair_regression_nonregression"]=safe_scores(initial,score,.002)
    # Re-run actual ear checker on the retained model; preserve original
    # gate semantics, rather than lowering the 90% threshold.
    A["ear_coverage"]=load_function("ear_render_quality")(hair_parts,views,scene,render,material,montage,O)
    A["checks"]["ear_coverage_90"]=A["ear_coverage"]["passed_proxy"]
    A["checks"]["frontal_hairline_90"]=hairline>=.90
    R["hair_sampled_clearance"]={"per_part":base_collision,"poses":["neutral","A","joy"],"not_full_sway_proof":True}
    A["checks"]["hair_collision_proxy_clear"]=sum(base_collision.values())==0
    A["checks"]["modular_sway_reverified"]=False
    montage([(diag(first[n],refs[n]),n+" BEFORE %.1f%%"%(initial["visible_"+n]*100)) for n in refs]+[(diag(vis[n],refs[n]),n+" AFTER %.1f%%"%(score["visible_"+n]*100)) for n in refs],"regression_hair_review.jpg",cols=5,cell=320)
    pose();hidehair(False)
    pics=[]
    for n,angle in (("front",0),("left30",30),("left90",90),("back",180),("right90",270),("right30",330)):
        pics.append((render("regression_final_"+n+".jpg",angle),n))
    montage(pics,"regression_final_review.jpg",cols=3,cell=512)
    R["elapsed_seconds"]=round(time.monotonic()-_started,3)
    R["remaining_failed_gates"]=[k for k,v in A["checks"].items() if not v]
    R["stop_reason"]="budget_or_plateau_or_target"
    A["status"]="review_only";A["quality_pass"]=False;A["releaseApproved"]=False
    checkpoint("final_regression");stage("final_regression_completed")
    print("REMAINING QUALITY GATES",R["remaining_failed_gates"],flush=True)
try:main()
except Exception as exc:
    A["errors"].append(str(exc));save();traceback.print_exc();raise
