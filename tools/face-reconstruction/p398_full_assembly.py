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
def export(name):
    bpy.ops.object.select_all(action="DESELECT")
    for o in bpy.context.scene.objects:
        if o.type in ("MESH","ARMATURE") and o.name.startswith("Character_"):o.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str((O/(name+".blend")).resolve()),copy=True,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/(name+".glb")).resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=True)
def finalize_animation(scene,morphs,hair_rig,hair_chains):
    # One preview timeline, with named markers for individual action ranges.
    # All mesh shape keys remain independently addressable by runtime.
    frame=1;fps=30;scene.render.fps=fps;clips={}
    for name in list(morphs):
        clips[name]={"start_frame":frame,"peak_frame":frame+6,"end_frame":frame+12}
        scene.timeline_markers.new(name,frame=frame)
        for ob in scene.objects:
            if ob.type!="MESH" or not ob.data.shape_keys:continue
            kb=ob.data.shape_keys.key_blocks.get(name)
            if not kb:continue
            for f,val in ((frame,0.),(frame+6,1.),(frame+12,0.)):
                kb.value=val;kb.keyframe_insert(data_path="value",frame=f)
        frame+=14
    if hair_rig is not None:
        for name,sign in (("hair_sway_L",-1),("hair_sway_R",1)):
            clips[name]={"start_frame":frame,"peak_frame":frame+6,"end_frame":frame+12}
            scene.timeline_markers.new(name,frame=frame)
            for part,(names,_,_) in hair_chains.items():
                for i,n in enumerate(names):
                    b=hair_rig.pose.bones[n];b.rotation_mode="XYZ"
                    for f,s in ((frame,0),(frame+6,sign),(frame+12,0)):
                        b.rotation_euler=(0,0,s*float(hair_rig.get("safe_sway_by_part",{}).get(part,0.))*(.035+.025*i));b.keyframe_insert(data_path="rotation_euler",frame=f)
            frame+=14
    scene.frame_start=1;scene.frame_end=frame;scene.frame_set(1)
    A["animation"]={"fps":fps,"clips":clips,"format":"shape keys and preview timeline","voice_sync":"VOICEVOX phoneme-time runtime contract; no actual dialogue audio alignment executed in this run"}
    (O/"viseme_mapping.json").write_text(json.dumps({"visemes":{n:clips[n] for n in "AIUEOM" if n in clips},"emotion_corrections":{n:"speech_fix_"+n for n in morphs if "speech_fix_"+n in morphs},"runtime":"audio clock drives normalized vowel and closure M; apply speech_fix_emotion at emotion weight; no audio provided"},indent=2))
    export("complete_candidate_INCOMPLETE")
    stage("animations_exported")

def modular_hair_quality(parts,movable,scene,render,montage,O,rig,chains,views):
    required={"fringe_center","fringe_left","fringe_right","sideburn_left","sideburn_right","ear_cover_left","ear_cover_right","ear_back_left","ear_back_right","rear_base","braid_left","braid_right","rear_hair_bun","nape","ribbon"}
    lookup={o.name.removeprefix("Character_hair_"):o for o in parts}
    assert required<=set(lookup),sorted(required-set(lookup))
    moving={"sideburn_left","sideburn_right","ear_back_left","ear_back_right","rear_base","nape","ribbon"}
    assert all(lookup[n].name in chains for n in moving),"missing mandatory sway chain"
    assert all(len(lookup[n].data.vertices)>0 and lookup[n].data.uv_layers for n in required)
    # Build the actual evaluated skin envelope for neutral and morph poses,
    # including separately assembled facial regions. Signed nearest-surface
    # distance is a local proxy; open patches and between-frame contacts
    # cannot be certified by it.
    faces=[o for o in scene.objects if o.type=="MESH" and o not in parts and (o.name.startswith(("Character_skin","Character_lid","Character_lip","Character_nose","Character_ear","Character_neck")))]
    assert faces,"face collision surfaces missing"
    anim=[o for o in scene.objects if o.type=="MESH" and o not in parts and o.data.shape_keys]
    pose_names=["neutral","A","joy"]
    def setpose(name,value=1.):
        for o in anim:
            for kb in list(o.data.shape_keys.key_blocks)[1:]:kb.value=value if kb.name==name else 0.
        bpy.context.view_layer.update()
    def envelope():
        dg=bpy.context.evaluated_depsgraph_get();vv=[];ff=[]
        for ob in faces:
            eo=ob.evaluated_get(dg);me=eo.to_mesh();off=len(vv)
            vv.extend(eo.matrix_world@v.co for v in me.vertices)
            ff.extend(tuple(off+i for i in p.vertices) for p in me.polygons)
            eo.to_mesh_clear()
        return BVHTree.FromPolygons(vv,ff,all_triangles=False)
    for name in ("A","joy"):
        assert any(o.data.shape_keys.key_blocks.get(name) is not None for o in anim),name
    inspect=[lookup[n] for n in sorted(required) if n.startswith(("fringe","sideburn","ear_cover","ear_back","nape")) or n in ("rear_base","ribbon")]
    # Fix the shared neutral hair against all three evaluated facial shapes.
    # Preserve root attachment and cap individual movement; residuals fail
    # the audit rather than being relabeled as a successful clearance test.
    audit={"parts":sorted(required),"moving":sorted(moving),"pose_names":pose_names,"clearance_target_head_units":.002,"method":"evaluated BVH nearest normal, sampled poses, not continuous collision proof","correction":{}}
    for ob in inspect:
        coords=np.array([tuple(v.co) for v in ob.data.vertices])
        cutoff=float(np.quantile(coords[:,2],.90))
        audit["correction"][ob.name]={"root_exclusion_z":cutoff,"max_displacement":0.}
    trees={}
    for name in pose_names:
        setpose(name);trees[name]=envelope()
    setpose("neutral")
    ear_constraints=[]
    source=json.loads((O/"p398_ear_source_audit.json").read_text())
    for n,angle in (("left90",90),("right90",270)):
        if not source.get(n,{}).get("reliable"):continue
        mask=np.asarray(Image.open(O/("p398_ear_"+n+"_exposed.png")).convert("L"))>0
        aa=math.radians(angle)
        ear_constraints.append((views[n],mask,np.array([math.cos(aa),math.sin(aa),0.]),np.array([math.sin(aa),-math.cos(aa),0.])))
    def exposes(p):
        p=np.asarray(tuple(p),float)
        for v,mask,ax,dr in ear_constraints:
            if p@dr<=.025:continue
            x=int(round(v["cx"]+(p@ax)*v["h"]));y=int(round(v["q"]["top"]+(1-p[2])*v["h"]))
            if 0<=y<mask.shape[0] and 0<=x<mask.shape[1] and mask[y,x]:return True
        return False
    for ob in inspect:
        orig=np.array([tuple(v.co) for v in ob.data.vertices]);cut=audit["correction"][ob.name]["root_exclusion_z"]
        for _ in range(10 if "_ear_back_" in ob.name else 6):
            for vert in ob.data.vertices:
                if orig[vert.index,2]>=cut:continue
                if ob.name.endswith(("rear_base","ribbon")):continue
                for tree in trees.values():
                    p=ob.matrix_world@vert.co;hit,no,_,dist=tree.find_nearest(p)
                    if hit is None or dist>.045:continue
                    signed=(p-hit).dot(no)
                    margin=.008 if "_ear_back_" in ob.name else .002
                    if signed<margin:
                        delta=min(.012,margin+.001-signed)
                        if "ear_cover" in ob.name:
                            # Move laterally, not along inconsistent normals on open ear patches.
                            sgn=-1 if ob.name.endswith("_left") else 1
                            d=Vector((sgn,0,0));q,_,_,_=tree.ray_cast(p+d*.5,-d,1.)
                            if q is not None:delta=max(delta,min(.025,float((q-p).dot(d))+.006))
                            no=d
                        new=ob.matrix_world.inverted()@(p+no*delta)
                        v=np.array(tuple(new))-orig[vert.index];length=np.linalg.norm(v)
                        proposed=Vector(orig[vert.index]+v*min(1,(.065 if "ear_cover" in ob.name else (.045 if "_ear_back_" in ob.name else .035))/max(length,1e-8)))
                        # Do not move a previously compatible hair vertex
                        # into positively observed ear skin during collision repair.
                        if "_ear_back_" in ob.name:
                            # Select a feasible 3D displacement against the
                            # entire evaluated head envelope, rather than
                            # pushing laterally into the measured ear opening.
                            start=ob.matrix_world@vert.co
                            initial=ob.matrix_world@Vector(orig[vert.index])
                            def clearance(q):
                                values=[]
                                for t in trees.values():
                                    h,n,_,d=t.find_nearest(q)
                                    if h is not None and d<=.045:values.append(float((q-h).dot(n)))
                                return min(values,default=.045)
                            current=clearance(start)
                            if current<margin:
                                side=-1 if ob.name.endswith("_left") else 1
                                directions=[no,Vector((0,1,0)),Vector((side*.35,1,0)),Vector((side*.5,1,-.25)),Vector((0,1,-.5)),Vector((0,1,.5)),Vector((side,0,0))]
                                best=None
                                for direction in directions:
                                    if direction.length<1e-8:continue
                                    d=direction.normalized()
                                    for step in (.004,.008,.012,.020,.032):
                                        q=start+d*step
                                        if (q-initial).length>.055:continue
                                        if exposes(q) and not exposes(start):continue
                                        c=clearance(q)
                                        if c<=current+1e-5:continue
                                        score=min(c,.012)-.12*(q-initial).length
                                        if best is None or score>best[0]:best=(score,q)
                                if best is not None:proposed=ob.matrix_world.inverted()@best[1]
                                else:continue
                        if ("_ear_cover_" in ob.name or "_ear_back_" in ob.name) and not exposes(p) and exposes(ob.matrix_world@proposed):
                            continue
                        vert.co=proposed
            ob.data.update()
        audit["correction"][ob.name]["max_displacement"]=float(max(np.linalg.norm(np.array([tuple(v.co) for v in ob.data.vertices])-orig,axis=1)))
    def inspect_pose(tree,objects):
        dg=bpy.context.evaluated_depsgraph_get();result={}
        for ob in objects:
            eo=ob.evaluated_get(dg);me=eo.to_mesh();bad=0;worst=0.;checked=0
            cut=audit["correction"].get(ob.name,{}).get("root_exclusion_z",float("inf"))
            for i,v in enumerate(me.vertices):
                if ob.data.vertices[i].co.z>=cut:continue
                p=eo.matrix_world@v.co;hit,no,_,dist=tree.find_nearest(p)
                if hit is None or dist>.045:continue
                checked+=1;s=float((p-hit).dot(no));worst=min(worst,s)
                bad+=int(s<-.001)
            eo.to_mesh_clear()
            result[ob.name]={"penetrating_vertices_proxy":bad,"near_surface_vertices":checked,"worst_signed":worst}
        return result
    def rotate(amplitudes,sign):
        for part,(names,_,_) in chains.items():
            amp=float(amplitudes.get(part,0.)) if isinstance(amplitudes,dict) else float(amplitudes)
            for i,n in enumerate(names):
                pb=rig.pose.bones[n];pb.rotation_mode="XYZ";pb.rotation_euler=(0,0,sign*amp*(.035+.025*i))
        bpy.context.view_layer.update()
    audit["neutral_and_morph_clearance"]={}
    for name in pose_names:
        setpose(name);audit["neutral_and_morph_clearance"][name]=inspect_pose(trees[name],inspect)
    base=sum(x["penetrating_vertices_proxy"] for q in audit["neutral_and_morph_clearance"].values() for x in q.values())
    audit["sway_trials"]=[]
    # Determine the highest passing amplitude for each independent chain.
    # A failing rear crown must not silence every free-hanging lock.
    chosen={n:0. for n in chains}
    pending=set(chains)
    for amp in (1.,.5,.25,.125,.0625,.03125,.015625,.0078125):
        if not pending:break
        trial={};bad=set()
        for name in pose_names:
            setpose(name)
            for sign in (-1,1):
                rotate({n:amp if n in pending else chosen[n] for n in chains},sign)
                q=inspect_pose(trees[name],inspect);trial[name+str(sign)]=q
                bad.update(n for n,x in q.items() if x["penetrating_vertices_proxy"]>0)
        passed=sorted(pending-bad)
        for n in passed:chosen[n]=amp
        pending.difference_update(passed)
        audit["sway_trials"].append({"amplitude":amp,"poses":trial,"new_passing_chains":passed,"passed":not bad})
    # Joint regression at the exact exported amplitudes. Test intermediate
    # poses as well as extrema, rather than extrapolating individual tests.
    combined={}
    for name in pose_names:
        setpose(name)
        for sign in (-1,-.5,.5,1):
            rotate(chosen,sign)
            combined[name+str(sign)]=inspect_pose(trees[name],inspect)
    rotate(0.,0);setpose("neutral")
    combined_bad=sum(x["penetrating_vertices_proxy"] for q in combined.values() for x in q.values())
    audit["sway_combined"]=combined
    audit["sway_combined_penetrations_proxy"]=combined_bad
    audit["sway_amplitude_by_part"]=chosen
    audit["unresolved_chains"]=sorted(pending)
    # Reject trivial barely-moving solutions. The smaller threshold on
    # attached posterior edge is an explicit design limit, not a waiver
    # of penetration checks. Actual simulation remains unverified.
    minimums={lookup[n].name:(.0625 if n=="rear_base" else .125) for n in moving}
    audit["minimum_amplitudes"]=minimums
    audit["all_mandatory_motion_minimum"]=all(chosen.get(n,0.)>=m for n,m in minimums.items())
    rig["safe_sway_by_part"]=chosen
    rig["safe_sway_amplitude_proxy"]=min(chosen.values(),default=0.)
    audit["sway_amplitude"]=float(rig["safe_sway_amplitude_proxy"])
    audit["pose_penetrations_proxy"]=base
    audit["passed_proxy"]=bool(base==0 and combined_bad==0 and not pending and audit["all_mandatory_motion_minimum"])
    (O/"p398_modular_hair_audit.json").write_text(json.dumps(audit,indent=2,allow_nan=False))
    items=[]
    for label,angle in (("front",0),("left30",30),("right30",330),("left90",90),("right90",270),("back",180)):
        items.append((render("p398_modular_"+label+".jpg",angle),label))
    for label,pose in (("open","A"),("smile","joy")):
        setpose(pose);items.append((render("p398_modular_"+label+".jpg",0),label))
    setpose("neutral")
    montage(items,"p398_modular_review.jpg",cols=4,cell=384)
    return audit



def frontal_hairline_quality(parts,hairdata,views,lm3,scene,render,material,montage,O):
    hd=next(x for x in hairdata if x["name"]=="front");v=views["front"]
    k=1.24*v["h"]/512;sc=hd["scale"];off=hd["offset"]
    af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-off[1])/sc)
    ref=np.asarray(Image.fromarray(hd["clean_mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
    # Restrict to the forehead/fringe band of this character, bounded by
    # the measured brow and temple landmarks, not a fixed image crop.
    yy,xx=np.indices(ref.shape);wx=(xx-256)*1.24/512;z=.5-(yy-256)*1.24/512
    eye=float(np.mean(lm3[[33,133,263,362],2]));top=float(np.max(lm3[[10,109,338],2]))
    width=float(max(abs(lm3[234,0]),abs(lm3[454,0])))*.97
    roi=(abs(wx)<=width)&(z>=eye+.015)&(z<=top+.035)
    white=material("Frontal hairline diagnostic hair",(1,1,1));black=material("Frontal hairline diagnostic skin",(0,0,0))
    stored={};old=tuple(scene.world.color)
    try:
        for ob in scene.objects:
            if ob.type!="MESH" or ob.hide_render:continue
            stored[ob.name]=list(ob.data.materials)
            for i in range(len(ob.data.materials)):ob.data.materials[i]=white if ob in parts and not ob.name.endswith("_ribbon") else black
        scene.world.color=(0,0,0)
        mask=render("p398_frontal_hairline_mask.png",0,kind="MATERIAL",flat=True)
        got=np.asarray(mask.convert("RGB")).max(axis=2)>127
    finally:
        scene.world.color=old
        for name,ms in stored.items():
            for i,m in enumerate(ms):bpy.data.objects[name].data.materials[i]=m
    intersection=int((got&ref&roi).sum());union=int(((got|ref)&roi).sum())
    score=intersection/max(1,union)
    rgb=np.zeros((512,512,3),np.uint8);rgb[got&ref&roi]=[65,215,125];rgb[ref&~got&roi]=[240,70,70];rgb[got&~ref&roi]=[65,140,245]
    source=Image.fromarray(hd["rgb"]).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.BICUBIC)
    actual=render("p398_frontal_hairline.jpg",0)
    montage([(source,"registered source"),(actual,"final model"),(Image.fromarray(rgb),"green match / red missing / blue excess")],"p398_frontal_hairline_review.jpg",cols=3,cell=440)
    report={"forehead_fringe_iou":score,"source_hair_pixels":int((ref&roi).sum()),"missing_pixels":int((ref&~got&roi).sum()),"extra_pixels":int((got&~ref&roi).sum()),"whole_front_iou":float((got&ref).sum()/max(1,(got|ref).sum())),"passed_proxy":bool(union>=100 and score>=.90),"mask_source_is_estimated":True,"native_hair_root_visibility_verified":False}
    (O/"p398_frontal_hairline_audit.json").write_text(json.dumps(report,indent=2))
    return report

def ear_render_quality(hair_parts,views,scene,render,material,montage,O):
    source=json.loads((O/"p398_ear_source_audit.json").read_text())
    white=material("Ear coverage diagnostic hair",(1,1,1));black=material("Ear coverage diagnostic skin",(0,0,0))
    stored={};items=[];result={}
    oldworld=tuple(scene.world.color)
    try:
        for ob in scene.objects:
            if ob.type!="MESH" or ob.hide_render:continue
            stored[ob.name]=list(ob.data.materials)
            for i in range(len(ob.data.materials)):ob.data.materials[i]=white if ob in hair_parts else black
        scene.world.color=(0,0,0)
        for n,angle in (("left90",90),("right90",270)):
            d=source.get(n,{})
            if not d.get("reliable"):
                result[n]={"passed":False,"reason":"source visibility unverified","source":d};continue
            v=views[n]
            pic=render("p398_ear_mask_"+n+".png",angle,kind="MATERIAL",flat=True)
            mask=np.asarray(pic.convert("RGB")).max(axis=2)>127
            # Render camera has orthographic scale 1.24, center z=.5.
            roi=np.asarray(Image.open(O/("p398_ear_"+n+"_roi.png")).convert("L"))>0
            expected=np.asarray(Image.open(O/("p398_ear_"+n+"_exposed.png")).convert("L"))>0
            covered=np.asarray(Image.open(O/("p398_ear_"+n+"_covered.png")).convert("L"))>0
            yy,xx=np.indices(roi.shape,dtype=float)
            rx=256+(xx-v["cx"])/v["h"]*512/1.24
            ry=256+((yy-v["q"]["top"])/v["h"]-.5)*512/1.24
            got=ndi.map_coordinates(mask.astype(float),[ry,rx],order=0,mode="constant",cval=0)>.5
            known=expected|covered;match=int(((expected&~got)|(covered&got)).sum());score=float(match/max(1,known.sum()))
            # Visibility proxy measures correct overlap, not required exposed area.
            # Attribute each actually occluded source pixel to its foremost
            # Blender object. Report overlaps per part, rather than guessing
            # which part covered the ear from its name.
            dg=bpy.context.evaluated_depsgraph_get();aa=math.radians(angle)
            ax=np.array([math.cos(aa),math.sin(aa),0.]);dr=np.array([math.sin(aa),-math.cos(aa),0.])
            occluders={};exposure_objects={}
            for y,x in np.argwhere(expected):
                u=(x-v["cx"])/v["h"];z=1-(y-v["q"]["top"])/v["h"]
                origin=Vector(ax*u+dr*3+np.array([0.,0.,z]))
                hit,loc,normal,index,ob,matrix=scene.ray_cast(dg,origin,Vector(-dr),distance=6.)
                name=ob.name if hit and ob else "no_geometry"
                dest=occluders if name.startswith("Character_hair_") else exposure_objects
                dest[name]=dest.get(name,0)+1
            result[n]={"occluding_parts_by_source_pixel":occluders,"exposed_geometry_by_source_pixel":exposure_objects,"passed":bool(score>=.90),"agreement_on_observed_pixels":score,"source_exposed_pixels":int(expected.sum()),"render_exposed_on_observed":int((known&~got).sum()),"source_covered_pixels":int(covered.sum()),"false_hair_occlusion":int((expected&got).sum()),"false_ear_exposure":int((covered&~got).sum()),"method":"native source classified visibility vs actual Blender hair mask","anatomical_region_approximate":True}
            rgb=np.zeros((*roi.shape,3),np.uint8);rgb[known]=[55,160,95];rgb[expected&got]=[235,65,60];rgb[covered&~got]=[65,130,240];rgb[roi&~known]=[240,170,55]
            items.extend([(pic,n+" actual hair mask"),(Image.fromarray(rgb).resize((roi.shape[1]*4,roi.shape[0]*4),Image.Resampling.NEAREST),n+" visibility residual")])
    finally:
        scene.world.color=oldworld
        for name,ms in stored.items():
            for i,m in enumerate(ms):bpy.data.objects[name].data.materials[i]=m
    report={"views":result,"passed_proxy":len(result)==2 and all(x["passed"] for x in result.values()),"verified_anatomy":False}
    (O/"p398_ear_render_audit.json").write_text(json.dumps(report,indent=2))
    if items:montage(items,"p398_ear_overlap_review.jpg",cols=2,cell=420)
    return report


def speech_pose_review(skin,scene,render,material,montage,O,morphs):
    anim=[ob for ob in scene.objects if ob.type=="MESH" and ob.data.shape_keys]
    def setpose(weights):
        for ob in anim:
            for k in list(ob.data.shape_keys.key_blocks)[1:]:k.value=float(weights.get(k.name,0.))
        bpy.context.view_layer.update()
    edges=np.array([tuple(e.vertices) for e in skin.data.edges]);V=np.array([tuple(v.co) for v in skin.data.vertices])
    L=np.linalg.norm(V[edges[:,0]]-V[edges[:,1]],axis=1)
    low=(V[edges,2].mean(axis=1)<.57)&(L>1e-5)
    def strain():
        dg=bpy.context.evaluated_depsgraph_get();ev=skin.evaluated_get(dg);me=ev.to_mesh()
        try:
            P=np.array([tuple(v.co) for v in me.vertices]);T=np.linalg.norm(P[edges[:,0]]-P[edges[:,1]],axis=1)
            q=np.abs(np.log(np.maximum(T[low],1e-6)/L[low]))
            return {"jaw_edge_log_strain_p95":float(np.quantile(q,.95)) if len(q) else None,"jaw_edge_log_strain_max":float(q.max()) if len(q) else None}
        finally:ev.to_mesh_clear()
    white=material("Speech oral diagnostic",(1,1,1));black=material("Speech exterior diagnostic",(0,0,0))
    def aperture(tag):
        stored={};old=tuple(scene.world.color)
        try:
            for ob in scene.objects:
                if ob.type!="MESH" or ob.hide_render:continue
                stored[ob.name]=list(ob.data.materials)
                for j in range(len(ob.data.materials)):ob.data.materials[j]=white if ob.name.startswith(("Character_oral_","Character_teeth_","Character_tongue")) else black
            scene.world.color=(0,0,0)
            pic=render("p398_speech_"+tag+"_mask.png",0,kind="MATERIAL",flat=True,center=(0,-.02,.60),zoom=.86)
            return int((np.asarray(pic.convert("RGB")).max(axis=2)>127).sum())
        finally:
            scene.world.color=old
            for name,ms in stored.items():
                for j,m in enumerate(ms):bpy.data.objects[name].data.materials[j]=m
    result={};pics=[]
    assert all(n in morphs for n in "AIUEOM"),"missing speech morph"
    setpose({"M":1});neutral=aperture("neutral_M")
    absolute_limit=0
    for emo in ("joy","anger","sadness","fun"):
        if emo not in morphs or "speech_fix_"+emo not in morphs:
            result[emo]={"passed":False,"reason":"missing emotion/correction"};continue
        rows={}
        for ph in "AIUEOM":
            setpose({emo:1,"speech_fix_"+emo:1,ph:1})
            q=strain();rows[ph]=q
            if ph in ("A","M"):
                pics.append((render("p398_speech_"+emo+"_"+ph+".jpg",0,center=(0,-.02,.60),zoom=.86),emo+" + "+ph))
                q["visible_oral_pixels"]=aperture(emo+"_"+ph)
        closed=rows["M"]["visible_oral_pixels"];opened=rows["A"]["visible_oral_pixels"]
        result[emo]={"poses":rows,"passed":bool(closed<=absolute_limit and opened>closed+5 and all(x["jaw_edge_log_strain_p95"] is not None and x["jaw_edge_log_strain_p95"]<=.25 for x in rows.values()))}
    setpose({})
    report={"neutral_closed_oral_pixels":neutral,"absolute_closed_oral_pixel_limit":absolute_limit,"emotions":result,"passed_proxy":neutral<=absolute_limit and len(result)==4 and all(q["passed"] for q in result.values()),"audio_sync_tested":False,"visual_jaw_quality_verified":False}
    (O/"p398_speech_audit.json").write_text(json.dumps(report,indent=2))
    if pics:montage(pics,"p398_speech_review.jpg",cols=4,cell=360)
    return report


def rebuild_neck_surface(skin,views,seam,chin,render,material,montage,O):
    # Operate on the welded topology. Correct neutral and every morph with
    # the same positional delta to preserve the head/neck interface.
    V=np.array([tuple(v.co) for v in skin.data.vertices],float)
    group=skin.vertex_groups.get("region_neck")
    ids={v.index for v in skin.data.vertices if group is not None and any(g.group==group.index for g in v.groups)}
    assert ids,"welded neck region missing"
    E=np.array([tuple(e.vertices) for e in skin.data.edges],int)
    a=np.r_[E[:,0],E[:,1]];b=np.r_[E[:,1],E[:,0]];deg=np.maximum(1,np.bincount(a,minlength=len(V)))[:,None]
    top=min(chin-.015,seam+.14)
    low=float(V[list(ids),2].min());z=V[:,2]
    weight=np.clip((top-z)/.05,0,1)*np.clip((z-low)/.010,0,1);weight=weight*weight*(3-2*weight)
    region=weight>.15
    def avg(P):
        out=np.zeros_like(P);np.add.at(out,a,P[b]);return out/deg
    def rough(P):
        return float(np.median(np.linalg.norm((avg(P)-P)[region],axis=1)))
    stations=np.linspace(low+.025,top-.015,15)
    def widths(P):
        out=[]
        for h in stations:
            q=P[abs(P[:,2]-h)<.018]
            if len(q)>=5:out.extend(np.ptp(q[:,:2],axis=0).tolist())
        return np.array(out)
    # Refit the welded cervical outline to measured front and both side
    # widths, not to the already bulging mesh. Use smooth cross-sections
    # with continuous blending to the jaw, no stacked ring geometry.
    before=rough(V);trials=[]
    def limits(n,h):
        q=views[n]["q"];vv=views[n]
        center=(np.interp(1-h,np.linspace(0,1,len(q["center"])),q["center"])-vv["cx"])/vv["h"]
        radius=np.interp(1-h,np.linspace(0,1,len(q["radius"])),q["radius"])/vv["h"]
        return center-radius,center+radius
    levels=np.linspace(low,top,96)
    xl,xr=limits("front",levels)
    l0,r0=limits("left90",levels);l1,r1=limits("right90",levels)
    yl=(l0-r1)/2;yr=(r0-l1)/2
    centers=np.column_stack(((xl+xr)/2,(yl+yr)/2));radii=np.column_stack(((xr-xl)/2,(yr-yl)/2))
    # Match only the representative source thickness. Do not copy row
    # noise or localized protrusions into the cervical surface.
    mid=(levels>=low+.20*(top-low))&(levels<=low+.60*(top-low))
    if not mid.any():mid=np.ones(len(levels),bool)
    radius=np.maximum(.01,np.median(radii[mid],axis=0))
    center0=np.median(centers[mid],axis=0)
    # Very mild linear taper from the observed lower to middle width.
    # Limit it to 5 percent; jaw transition remains anatomical.
    low_width=np.median(radii[:max(3,len(radii)//5)],axis=0)
    taper=np.clip(low_width/radius-1.,-.05,.05)
    s=np.clip((z-low)/max(.001,top-low),0,1)
    C=np.broadcast_to(center0,(len(V),2)).copy()
    R0=radius[None,:]*(1+(1-s[:,None])*taper[None,:])
    rel=(V[:,:2]-C)/R0;rad=np.linalg.norm(rel,axis=1)
    phi=np.arctan2(rel[:,1],rel[:,0])
    interior=(z<low+.010)&(rad<.65)
    # Use a wider, continuous jaw/neck transition instead of a sudden
    # ridge below the chin. No change to lip and face anatomy above top.
    span=min(.095,max(.035,(top-low)*.46))
    profile_weight=np.clip((top-z)/span,0,1)
    profile_weight=profile_weight*profile_weight*(3-2*profile_weight)
    active=(profile_weight>.95)&(~interior)&(rad>.45)
    assert active.any(),"missing cervical surface samples"
    def fit_error(P):
        rr=np.linalg.norm((P[:,:2]-C)/R0,axis=1)
        return float(np.quantile(abs(rr[active]-1),.95))
    initial_error=fit_error(V)
    best=V.copy()
    # Smooth angular coordinate and vertical spacing on the existing
    # welded topology, then project side-wall vertices exactly to the
    # smooth elliptical profile. Preserve the base cap and jaw.
    P=V.copy()
    for _ in range(18):
        P+=.22*profile_weight[:,None]*(avg(P)-P)
        P[:,2]=np.clip(P[:,2],low,top) * profile_weight + V[:,2]*(1-profile_weight)
        p=(P[:,:2]-C)/R0
        direction=p/np.maximum(np.linalg.norm(p,axis=1),1e-6)[:,None]
        direction[rad<.12]=np.column_stack((np.cos(phi),np.sin(phi)))[rad<.12]
        target=C+R0*direction
        target[interior]=V[interior,:2]
        P[:,:2]=P[:,:2]*(1-profile_weight[:,None])+target*profile_weight[:,None]
    best=P;besterr=rough(best);best_loss=fit_error(best)
    trials.append({"method":"width-only elliptic fairing","roughness":besterr,"source_profile_radial_error_p95":best_loss,"accepted":True})
    (O/"p398_neck_profile_audit.json").write_text(json.dumps({"before":initial_error,"after":best_loss,"source_views":["front","left90","right90"],"method":"smooth width-only ellipse; preserved welded jaw transition","representative_source_width":(2*radius).tolist(),"radius_taper_fraction":taper.tolist(),"center":center0.tolist(),"jaw_blend_top":top,"jaw_blend_span":span,"elliptic_hidden_depth_inferred":True},indent=2))
    delta=best-V
    for i,v in enumerate(skin.data.vertices):v.co=Vector(best[i])
    if skin.data.shape_keys:
        for key in skin.data.shape_keys.key_blocks:
            for i,p in enumerate(key.data):
                if key.name=="Basis":p.co=Vector(best[i])
                else:
                    p.co=Vector(best[i])+ (p.co-Vector(V[i]))*(1.-profile_weight[i])
    skin.data.update()
    # Bake a continuous correction into the existing UV atlas, keeping the
    # skin material and UV seam locations unchanged. No new material strip.
    # PNGs are encoded sRGB; avoid writing linear values into byte images.
    uv=skin.data.uv_layers.active
    assert uv,"skin UV absent"
    skin.data.calc_loop_triangles()
    atlas_records=[]
    groups={}
    for p in skin.data.polygons:
        mat0=skin.data.materials[p.material_index]
        if not mat0 or not mat0.use_nodes:continue
        node=next((q for q in mat0.node_tree.nodes if q.type=="TEX_IMAGE" and q.image),None)
        if node is not None:groups.setdefault(node.image.name,{"im":node.image,"nodes":{},"faces":set()})
        else:continue
        groups[node.image.name]["faces"].add(p.index);groups[node.image.name]["nodes"][mat0.name]=node
    # Neutral 4K source samples; derive a neck tone from observed skin
    # and use a smooth height field with a broad upper transition.
    tex_colors=[];tex_angles=[]
    for n,v in views.items():
        path=Path("work/p398_input_restore")/("bald_"+n+"_skin4k.jpg")
        if not path.is_file():continue
        q=v["q"];pic=np.asarray(Image.open(path).convert("RGB"));hh,ww=pic.shape[:2]
        y0=int(np.clip((q["top"]+(1-(low+top)/2)*v["h"])*hh/q["rgb"].shape[0],0,hh-1))
        x0=int(np.clip(v["cx"]*ww/q["rgb"].shape[1],0,ww-1))
        yy=max(2,int(hh*.018));xx=max(2,int(ww*.022))
        roi=pic[max(0,y0-yy):min(hh,y0+yy+1),max(0,x0-xx):min(ww,x0+xx+1)].reshape(-1,3).astype(float)/255
        valid=(roi[:,0]>roi[:,2]+.035)&(roi.mean(axis=1)>.32)&(roi.mean(axis=1)<.93)
        if valid.sum()>15:
            tex_colors.append(np.median(roi[valid],axis=0));tex_angles.append(math.radians(v["a"]))
    assert len(tex_colors)>=3,"neutral neck texture evidence insufficient"
    colors=np.array(tex_colors);angs=np.array(tex_angles)
    neutral=np.median(colors,axis=0)
    # Normalize lighting variation rather than bake dark shadows back in.
    colors=.65*neutral+.35*np.clip(colors,neutral-.07,neutral+.07)
    blend_top=chin+.015
    def neck_color(pos):
        angle=np.arctan2(pos[:,0],-pos[:,1])
        weight=np.exp(3*(np.cos(angle[:,None]-angs[None,:])-1))
        rgb=(weight@colors)/np.maximum(weight.sum(axis=1,keepdims=True),1e-8)
        return rgb
    def mix_weight(pos):
        # Posterior transition higher than anterior, preserving jaw/lips.
        front=np.clip(-pos[:,1]/.12,0,1)
        ztop=blend_top+.045*(1-front)
        t=np.clip((ztop-pos[:,2])/.085,0,1)
        return t*t*(3-2*t)
    for key,rec in groups.items():
        im=rec["im"];path=Path(bpy.path.abspath(im.filepath_raw))
        if not path.is_file():
            path=O/("p398_neck_original_"+str(len(atlas_records))+".png");im.save_render(str(path.resolve()))
        original=np.asarray(Image.open(path).convert("RGB"),dtype=np.uint8)
        h,w=original.shape[:2];out=original.copy()
        occupied=np.zeros((h,w),bool);affected=np.zeros((h,w),bool)
        count=0
        for tri in skin.data.loop_triangles:
            if tri.polygon_index not in rec["faces"]:continue
            u=np.array([tuple(uv.data[i].uv) for i in tri.loops],float)
            u[:,0]*=w-1;u[:,1]=(1-u[:,1])*(h-1)
            lo=np.maximum(0,np.floor(u.min(axis=0)).astype(int));hi=np.minimum([w-1,h-1],np.ceil(u.max(axis=0)).astype(int))
            if np.any(hi<lo):continue
            matrix=np.stack((u[1]-u[0],u[2]-u[0]),axis=1)
            if abs(np.linalg.det(matrix))<1e-8:continue
            x,y=np.meshgrid(np.arange(lo[0],hi[0]+1),np.arange(lo[1],hi[1]+1));pt=np.stack((x.ravel(),y.ravel()),axis=1)
            b2=(pt-u[0])@np.linalg.inv(matrix).T
            bary=np.column_stack((1-b2.sum(axis=1),b2));good=(bary>=-1e-5).all(axis=1)
            if not good.any():continue
            pt=pt[good];bary=bary[good];px=pt[:,0];py=pt[:,1];occupied[py,px]=True
            p0=best[np.array(tri.vertices)];pos=bary@p0
            mix=mix_weight(pos)
            active=mix>1e-4
            if not active.any():continue
            px=px[active];py=py[active];pos=pos[active];mix=mix[active]
            base=original[py,px].astype(float)/255.
            target=neck_color(pos)
            out[py,px]=np.uint8(np.clip((base*(1-mix[:,None])+target*mix[:,None])*255+.5,0,255))
            affected[py,px]=True;count+=len(px)
        assert count>0,"no neck UV pixels baked"
        # Pad only unoccupied texels around corrected islands.
        d,idx=ndi.distance_transform_edt(~affected,return_indices=True);pad=(d<=5)&~occupied
        out[pad]=out[idx[0][pad],idx[1][pad]]
        path=O/("p398_neck_baked_skin_"+str(len(atlas_records))+".png");Image.fromarray(out).save(path)
        baked=bpy.data.images.load(str(path.resolve()),check_existing=False);baked.pack()
        for node in rec["nodes"].values():node.image=baked
        atlas_records.append({"image":str(path),"corrected_pixels":count,"atlas_size":[w,h]})
    assert atlas_records,"no skin texture atlas"
    skin.data.update()
    pics=[];seam_errors=[]
    for n,ang in (("front",0),("left",90),("right",270),("back",180)):
        shaded=render("p398_neck_final_"+n+".jpg",ang,center=(0,0,.24),zoom=.68)
        flat=render("p398_neck_flat_"+n+".png",ang,flat=True,center=(0,0,.24),zoom=.68)
        pics.append((shaded,n+" rebuilt neck"))
        rgb=np.asarray(flat.convert("RGB"),float)/255.
        y=int(round(256+(.24-top)*512/.68))
        lo=max(2,y-8);hi=min(510,y+8)
        if hi>lo:
            # central skin band away from silhouette; adjacent-row color jump.
            q=rgb[lo:hi,232:280];seam_errors.append(float(np.quantile(np.linalg.norm(np.diff(q,axis=0),axis=2),.90)))
    montage(pics,"p398_neck_final_review.jpg",cols=4,cell=360)
    report={"roughness_before":before,"roughness_after":besterr,"trials":trials,"source_profile_error_before":initial_error,"source_profile_error_after":best_loss,"source_views":len(tex_colors),"atlas_records":atlas_records,"single_existing_uv":True,"flat_render_seam_jump_p90":seam_errors,"passed_proxy":bool(best_loss<=.10 and best_loss<=initial_error and len(seam_errors)==4 and max(seam_errors)<=.16),"visual_seam_verified":False}
    (O/"p398_neck_final_audit.json").write_text(json.dumps(report,indent=2))
    return report


def build_inner_lip_surface(headV,headF,edge_count,band,morphs,side_of_lip,slit_mid,oldmat,uvdata,loopids,mats,mesh,O):
    # Reconstruct the missing mucosal return surface from the actual
    # retained cut boundary. The upper/lower edges remain separate in A-I-U-E-O.
    boundary_edges={k for k,e in edge_count.items() if e[0]>0 and e[1]>0}
    ids=sorted({i for e in boundary_edges for i in e});idx={j:i for i,j in enumerate(ids)}
    assert len(ids)>=6,"oral rim topology missing"
    V=np.asarray(headV)[ids].copy();sign=np.asarray(side_of_lip)[ids]
    # The inner edge returns slightly behind the visible lip edge. It is
    # not a separate face covering the mouth or an oral visibility toggle.
    offset=np.zeros_like(V);offset[:,1]=.0035;offset[:,2]=-sign*.0017
    deep=offset.copy();deep[:,1]=.009;deep[:,2]=-sign*.003
    vertices=np.concatenate((V,V+offset,V+deep));faces=[];uvs=[];material_ids=[]
    for j,face in enumerate(headF):
        if band[j]:continue
        for k,u in enumerate(face):
            v=face[(k+1)%len(face)]
            if tuple(sorted((u,v))) not in boundary_edges:continue
            i0,i1=idx[u],idx[v]
            for row in range(2):
                s=row*len(ids);t=(row+1)*len(ids)
                faces.append((i1+s,i0+s,i0+t,i1+t))
                material_ids.append(mats[j])
                if uvdata:
                    a=uvdata[loopids[j][k]];b=uvdata[loopids[j][(k+1)%len(face)]]
                    uvs.append((b,a,a,b))
    assert faces,"no retained oral boundary faces"
    ob=mesh("Character_lip_inner_rim",vertices,faces)
    for m in oldmat:ob.data.materials.append(m)
    uv=ob.data.uv_layers.new(name="Lip return source UV") if uvdata else None
    for j,p in enumerate(ob.data.polygons):
        p.material_index=material_ids[j]
        if uv:
            for i,xy in zip(p.loop_indices,uvs[j]):uv.data[i].uv=xy
    ob.shape_key_add(name="Basis")
    for name,disp in morphs.items():
        D=np.asarray(disp)[ids];outer=V+D;inner=V+offset+D;rear=V+deep+D
        if name=="M":
            # A true shared contact curve across both inner rims. The
            # small overlap addresses discrete edge tessellation; the
            # outer lips retain the measured target and the oral cavity
            # remains present in all poses.
            inner[:,2]=slit_mid(outer[:,0])-sign*.006
            inner[:,1]=outer[:,1]+.002
            rear[:,2]=slit_mid(outer[:,0])-sign*.010
            rear[:,1]=outer[:,1]+.007
        kb=ob.shape_key_add(name=name)
        for i,p in enumerate(np.concatenate((outer,inner,rear))):kb.data[i].co=Vector(p)
    rec={"boundary_vertices":len(ids),"rim_faces":len(faces),"upper_vertices":int((sign>0).sum()),"lower_vertices":int((sign<0).sum()),"source_uv_preserved":bool(uv),"closure_from_geometry":True}
    (O/"p398_inner_lip_audit.json").write_text(json.dumps(rec,indent=2))
    return rec

def main():
    fast=os.environ.get("P392_MODE","FAST")=="FAST"
    A["mode"]="FAST" if fast else "FULL";p392=runpy.run_path("tools/face-reconstruction/p392_detail.py");p393=runpy.run_path("tools/face-reconstruction/p398_volume.py")
    source=P/"anatomical_head_INCOMPLETE.blend";assert source.is_file(),"P379 base export missing"
    base=json.loads((P/"audit.json").read_text());A["base_geometry_gate"]=base.get("geometry_gate",False);A["base_render_metrics"]=base.get("actual_render_silhouettes",{})
    bpy.ops.wm.open_mainfile(filepath=str(source.resolve()))
    head=bpy.data.objects.get("Character_head") or bpy.data.objects.get("Character_UNSPLIT_REVIEW");neck=bpy.data.objects.get("Character_neck")
    assert head and neck,"separated head/neck required"
    subprocess.run([os.environ["LANDMARK_PYTHON"],"tools/face-reconstruction/p392_detect_actions.py",str(N),str(O)],check=True,timeout=240)
    D=json.loads((O/"action_source_landmarks.json").read_text())
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py",run_name="p380_source")
    views={}
    for n,a in src["ANGLES"].items():
        q=src["prepare"](Image.open(N/("bald_"+n+".png")),"bald")
        views[n]={"q":q,"a":a,"h":q["bottom"]-q["top"],"cx":float(np.median(q["center"][145:365]))}
    v=views["front"];h=v["h"];cx=v["cx"];top=v["q"]["top"]
    lm=np.array(D["bald_front"]["points"],float);target=np.stack(((lm[:,0]-cx)/h,1-(lm[:,1]-top)/h),axis=1)
    A["input"]={"file":os.environ["FACE_SHEET"],"native_front_size":D["bald_front"]["size"],"source_only":True,"image_generation_api_calls":0}
    # Record native observations and the normalized geometric constraints.
    # Upsampled coordinates are never counted as newly observed detail.
    dims={"units":"native pixels and normalized bald head height","bald":{},"hair":{},"mouth":{},"features":{}}
    def bounds(p):
        p=np.asarray(p,float);return {"min":p.min(axis=0).tolist(),"max":p.max(axis=0).tolist(),"width":float(np.ptp(p[:,0])),"height":float(np.ptp(p[:,1]))}
    for n,v0 in views.items():
        q=v0["q"];rows=[]
        for y,row in enumerate(q["mask"]):
            xs=np.flatnonzero(row)
            if len(xs):rows.append([y,int(xs.min()),int(xs.max())])
        dims["bald"][n]={"native_head_height":v0["h"],"native_rows_y_left_right":rows}
    ids0={"eye_L":[33,133,159,145],"eye_R":[263,362,386,374],"iris_L":[468,469,470,471,472],"iris_R":[473,474,475,476,477],"nose":[1,2,4,5,6,19,94,98,327,168,195,197],"lips":[61,291,0,17,13,14,78,308],"jaw":[152,172,136,150,149,176,148,377,400,378,379,365,397]}
    for n,ids in ids0.items():
        dims["features"][n]={"native_points":lm[ids,:2].tolist(),"native_extent":bounds(lm[ids,:2]),"normalized_extent":bounds(target[ids])}
    (O/"source_dimensions.json").write_text(json.dumps(dims,indent=2))
    stage("source_measurements")
    scene=bpy.context.scene;cam=scene.camera
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard";scene.display.shading.background_type="WORLD";scene.world.color=(.13,.13,.13)
    def render(name,a=0,e=0,kind="TEXTURE",flat=False,center=(0,0,.5),zoom=1.24):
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
    # Real before/after back comparison and a smooth, small cranial/neck
    # contour fit. Apply identical height-dependent transform to both rims.
    def vertices(o):return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],float)
    old={o.name:vertices(o) for o in (head,neck)}
    vv=np.concatenate(list(old.values()));zz=np.linspace(.02,.98,97)
    def extrema(z,axis,points):
        lo=[];hi=[]
        for y in z:
            m=abs(points[:,2]-y)<.016;p=points[m]@axis
            lo.append(float(p.min()) if len(p) else np.nan);hi.append(float(p.max()) if len(p) else np.nan)
        def fill(x):
            x=np.array(x);ok=np.isfinite(x);return ndi.gaussian_filter1d(np.interp(z,z[ok],x[ok]),1.5)
        return fill(lo),fill(hi)
    def desired(n):
        v=views[n];q=v["q"];t=(1-zz)*1023;ix=np.arange(1024)
        l=(q["center"]-q["radius"]-v["cx"])/v["h"];r=(q["center"]+q["radius"]-v["cx"])/v["h"]
        return np.interp(t,ix,l),np.interp(t,ix,r)
    fl,fr=desired("front");bl,br=desired("back");tl=(fl-br)/2;tr=(fr-bl)/2
    l,r=extrema(zz,np.array([1.,0,0]),vv);ratio=np.clip((tr-tl)/np.maximum(r-l,.01),.88,1.12);shift=np.clip((tl+tr-l-r)/2,-.015,.015)
    def transform(v,strength):
        z=v[:,2];x=v[:,0];y=v[:,1];rear=np.clip((y+.02)/.20,0,1);rear=rear*rear*(3-2*rear)
        w=strength*rear;out=v.copy();mid=np.interp(z,zz,(l+r)/2)
        out[:,0]=x+w*((x-mid)*(np.interp(z,zz,ratio)-1)+np.interp(z,zz,shift))
        return out
    def proxy(points):
        scores={}
        for n,v in views.items():
            a=math.radians(v["a"]);axis=np.array([math.cos(a),math.sin(a),0]);a0,b0=extrema(zz,axis,points);c,d=desired(n)
            scores[n]=float(np.maximum(0,np.minimum(b0,d)-np.maximum(a0,c)).sum()/max(1e-9,(np.maximum(b0,d)-np.minimum(a0,c)).sum()))
        return scores
    baseline=proxy(vv);best=0;score=baseline["back"];trials=[]
    for s in (.2,.4,.6,.8,1.):
        m=proxy(transform(vv,s));ok=m["back"]>score and all(m[n]>=baseline[n]-.006 for n in m)
        trials.append({"strength":s,"proxy":m,"accepted":bool(ok)})
        if ok:best=s;score=m["back"]
    for o in (head,neck):
        pts=transform(old[o.name],best);inv=o.matrix_world.inverted()
        for v,p in zip(o.data.vertices,pts):v.co=inv@Vector(p)
        o.data.update()
    A["rear_fit"]={"baseline_proxy":baseline,"selected_strength":best,"trials":trials,"not_actual_render_iou":True}
    # Fit cervical cross-sections to the measured front/back and both side
    # widths. Same mapping on the two pieces preserves the Assy seam.
    # The ellipse is an anatomical regularizer, not observed hidden depth.
    nl,nr=desired("left90");ql,qr=desired("right90")
    yl=(nl-qr)/2;yr=(nr-ql)/2
    tcx=ndi.gaussian_filter1d((tl+tr)/2,2);tcy=ndi.gaussian_filter1d((yl+yr)/2,2)
    trx=ndi.gaussian_filter1d(np.maximum((tr-tl)/2,.015),2);try_=ndi.gaussian_filter1d(np.maximum((yr-yl)/2,.015),2)
    neckpts={o.name:vertices(o) for o in (head,neck)}
    joined=np.concatenate(list(neckpts.values()))
    ox0,ox1=extrema(zz,np.array([1.,0,0]),joined);oy0,oy1=extrema(zz,np.array([0.,1,0]),joined)
    ocx=(ox0+ox1)/2;ocy=(oy0+oy1)/2;orx=np.maximum((ox1-ox0)/2,.01);ory=np.maximum((oy1-oy0)/2,.01)
    chin=float(target[152,1]);seam=float(base["head_neck"].get("seam_z",.12))
    upper=max(seam+.025,chin-.025);lower=min(seam,max(.03,upper-.06))
    def neck_fit(p,strength):
        out=p.copy();z=np.clip(p[:,2],zz[0],zz[-1])
        x0=np.interp(z,zz,ocx);y0=np.interp(z,zz,ocy)
        u=(p[:,0]-x0)/np.interp(z,zz,orx);v=(p[:,1]-y0)/np.interp(z,zz,ory)
        r=np.sqrt(u*u+v*v);a=np.arctan2(v,u)
        # Preserve cap interior while rounding the actual cervical surface.
        radial=np.minimum(r,1.)
        # Preserve interior and cut-cap vertices; do not force every
        # point at a station onto the outer ellipse.
        nx=np.interp(z,zz,tcx)+np.interp(z,zz,trx)*radial*np.cos(a)
        ny=np.interp(z,zz,tcy)+np.interp(z,zz,try_)*radial*np.sin(a)
        w=np.clip((upper-p[:,2])/max(.015,upper-lower),0,1);w=w*w*(3-2*w)*strength
        out[:,0]=(1-w)*p[:,0]+w*nx;out[:,1]=(1-w)*p[:,1]+w*ny
        return out
    stations=np.linspace(.015,min(upper-.005,max(.025,seam)),33)
    def neck_errors(p):
        xx0,xx1=extrema(stations,np.array([1.,0,0]),p);yy0,yy1=extrema(stations,np.array([0.,1,0]),p)
        xw=np.interp(stations,zz,2*trx);yw=np.interp(stations,zz,2*try_)
        return float(np.mean(abs(xx1-xx0-xw)/np.maximum(xw,.02)+abs(yy1-yy0-yw)/np.maximum(yw,.02))/2)
    before=neck_errors(joined);besterr=before;strength=0.
    for s in (.25,.50,.75,1.):
        err=neck_errors(neck_fit(joined,s))
        if err<besterr:strength=s;besterr=err
    # Rounding is desirable even when the silhouette already matches, but
    # accept only a candidate that does not worsen the measured dimensions.
    if strength==0 and neck_errors(neck_fit(joined,.50))<=before+.005:strength=.50;besterr=neck_errors(neck_fit(joined,strength))
    for o in (head,neck):
        pts=neck_fit(neckpts[o.name],strength);inv=o.matrix_world.inverted()
        for vert,p in zip(o.data.vertices,pts):vert.co=inv@Vector(p)
        o.data.update()
    dims["neck"]={"stations_z":stations.tolist(),"target_width":np.interp(stations,zz,2*trx).tolist(),"target_depth":np.interp(stations,zz,2*try_).tolist(),"before_dimension_relative_error":before,"after_dimension_relative_error":besterr,"selected_strength":strength,"unobserved_cross_section_regularized":True}
    A["neck_dimensions"]=dims["neck"]
    # Actual neutral flat render is compared at corresponding source
    # coordinates, not lit material thumbnails.
    original=Image.open(N/"bald_front.png").convert("RGB")
    k=1.24*h/512;tr0=(k,0,cx-k*256,0,k,top+h/2-k*256)
    ref=original.transform((512,512),Image.Transform.AFFINE,tr0,Image.Resampling.BICUBIC)
    precolor=render("skin_before_flat.jpg",flat=True)
    def rgb_sample(pic):
        rgb=np.asarray(pic.convert("RGB"),float)/255.;yy,xx=np.indices(rgb.shape[:2])
        wx=(xx-256)*1.24/512;wz=.5-(yy-256)*1.24/512
        # Exclude eyes, nose, lips, silhouette edge and background.
        mask=(abs(wx)<.065)&(wz>.76)&(wz<.86)
        mask|=(abs(wx)>.08)&(abs(wx)<.13)&(wz>.49)&(wz<.60)
        return np.median(rgb[mask],axis=0)
    source_rgb=rgb_sample(ref);model_rgb=rgb_sample(precolor)
    ratio_rgb=np.clip(source_rgb/np.maximum(model_rgb,.10),.80,1.60)
    images={}
    for o in (head,neck):
        for mat in o.data.materials:
            if not mat or not mat.use_nodes:continue
            for node in mat.node_tree.nodes:
                if node.type=="TEX_IMAGE" and node.image:images[node.image.name]=node.image
    changes=[]
    for im in images.values():
        w,h0=im.size;pix=np.empty(w*h0*4,np.float32);im.pixels.foreach_get(pix);rgba=pix.reshape(h0,w,4)
        # Blender image pixel buffer is scene-linear. Use a bounded gain
        # based on sRGB render comparison; avoid indiscriminate whitening.
        gain=ratio_rgb**2.2
        oldrgb=rgba[:,:,:3].copy();rgba[:,:,:3]=np.clip(oldrgb*gain,0,1)
        # Fill only the neck UV islands with a locally regularized color.
        # Preserve observed facial detail, lips and eye-region contrast.
        from PIL import ImageDraw
        maskimg=Image.new("L",(w,h0),0);draw=ImageDraw.Draw(maskimg)
        uv=neck.data.uv_layers.active
        if uv:
            for poly in neck.data.polygons:
                mat=neck.data.materials[poly.material_index]
                if not mat or not mat.use_nodes or not any(n.type=="TEX_IMAGE" and n.image==im for n in mat.node_tree.nodes):continue
                draw.polygon([(float(uv.data[i].uv.x*(w-1)),float(uv.data[i].uv.y*(h0-1))) for i in poly.loop_indices],fill=255)
            m=np.asarray(maskimg)>0
            if m.any():
                sr=np.asarray(ref,float)/255;sy,sx=np.indices(sr.shape[:2]);wx=(sx-256)*1.24/512;wz=.5-(sy-256)*1.24/512
                mm=(abs(wx)<.04)&(wz>.035)&(wz<max(.06,min(seam,.16)))
                if mm.any():
                    rgb=np.median(sr[mm],axis=0);linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
                    blend=ndi.gaussian_filter(m.astype(np.float32),2.)*.58
                    rgba[:,:,:3]=rgba[:,:,:3]*(1-blend[:,:,None])+linear[None,None,:]*blend[:,:,None]
        im.pixels.foreach_set(rgba.ravel());im.update()
        path=(O/"skin_corrected.png").resolve();im.filepath_raw=str(path);im.file_format="PNG";im.save();im.pack()
        changes.append(im.name)
    aftercolor=render("skin_after_flat.jpg",flat=True);after_rgb=rgb_sample(aftercolor)
    montage([(ref,"source"),(precolor,"before flat"),(aftercolor,"after flat")],"skin_color_review.jpg",cols=3)
    A["skin_color"]={"source_srgb":source_rgb.tolist(),"before_srgb":model_rgb.tolist(),"after_srgb":after_rgb.tolist(),"applied_gain_srgb":ratio_rgb.tolist(),"images":changes,"before_mae":float(np.mean(abs(source_rgb-model_rgb))),"after_mae":float(np.mean(abs(source_rgb-after_rgb))),"not_true_intrinsic_albedo":True}
    (O/"source_dimensions.json").write_text(json.dumps(dims,indent=2))
    stage("rear_contour")
    if not fast:
        render("bald_before_parts_front.jpg");render("bald_before_parts_back.jpg",180)
        export("bald_corrected_INCOMPLETE")
    # Actual surface points from frontal rays. Never count detector-inferred
    # hidden landmarks as measured depth.
    A["face_detail"]=p393["fit_face"](head,neck,target,float(base["head_neck"]["seam_z"]),O);save()
    # Local posterior cervical profile fit includes upper neck and nape
    # above the old seam-only station range. One mapping on both meshes
    # prevents a new seam. The raw source silhouette remains authoritative.
    npre=[(render("p398_neck_before_"+n+".jpg",ang,center=(0,0,.24),zoom=.68),n+" before") for n,ang in (("left",90),("right",270),("back",180))]
    nparts={o.name:vertices(o) for o in (head,neck)}
    allv=np.concatenate(list(nparts.values()))
    zlo=.012;zhi=min(.65,max(chin+.16,seam+.12));nz=np.linspace(zlo,zhi,240)
    c0,c1=extrema(nz,np.array([0.,1.,0.]),allv)
    want=np.interp(nz,zz,yr)
    want=ndi.gaussian_filter1d(want,5)
    # Correct only excess posterior projection; retain anterior throat
    # and the observed chin. Use smooth bounded displacement field.
    excess=np.maximum(c1-want,0)
    excess=ndi.gaussian_filter1d(excess,5)
    def posterior_fit(p,strength):
        out=p.copy();z=p[:,2]
        edge=np.interp(z,nz,c1);front=np.interp(z,nz,c0)
        rear=np.clip((p[:,1]-(front+edge)/2)/np.maximum(.018,(edge-front)/2),0,1)
        rear=rear*rear*(3-2*rear)
        topfade=np.clip((zhi-z)/.065,0,1);bottomfade=np.clip(z/.035,0,1)
        dz=np.minimum(np.interp(z,nz,excess),.065)*rear*topfade*bottomfade*strength
        out[:,1]-=dz
        return out
    def nerr(p):
        _,y1=extrema(nz,np.array([0.,1.,0.]),p)
        return float(np.mean(np.maximum(y1-want,0)))
    eb=nerr(allv);best=eb;chosen=0.
    for st in (.35,.65,.85,1.):
        ee=nerr(posterior_fit(allv,st))
        if ee<best:best=ee;chosen=st
    for o in (head,neck):
        pts=posterior_fit(nparts[o.name],chosen);inv=o.matrix_world.inverted()
        for vert,p in zip(o.data.vertices,pts):vert.co=inv@Vector(p)
        o.data.update()
    nafter=[(render("p398_neck_after_"+n+".jpg",ang,center=(0,0,.24),zoom=.68),n+" after") for n,ang in (("left",90),("right",270),("back",180))]
    montage(npre+nafter,"p398_neck_review.jpg",cols=3,cell=420)
    A["posterior_neck"]={"stations":240,"z_range":[zlo,zhi],"source_posterior":want.tolist(),"initial_profile":c1.tolist(),"excess_before":eb,"excess_after":best,"selected_strength":chosen,"both_rims_same_mapping":True,"render_comparison_saved":True}
    (O/"p398_neck_audit.json").write_text(json.dumps(A["posterior_neck"],indent=2));save()
    earfix=runpy.run_path("tools/face-reconstruction/p398_ear_repair.py")
    A["ear_geometry"]=earfix["repair_geometry"](head,target,O);save()
    headV=vertices(head);headF=[tuple(p.vertices) for p in head.data.polygons]
    tree=BVHTree.FromPolygons([Vector(x) for x in headV],headF,all_triangles=False)
    lm3=[];hitflags=[]
    for x,z in target[:468]:
        hit,_,_,_=tree.ray_cast(Vector((float(x),-3,float(z))),Vector((0,1,0)),6)
        if hit is None:hit,_,_,_=tree.find_nearest(Vector((float(x),-.15,float(z))));hitflags.append(False)
        else:hitflags.append(True)
        lm3.append(tuple(hit))
    lm3=np.array(lm3);assert sum(hitflags)>=380
    # Distinct face sets are cut out of the existing actual skin topology.
    # All source vertices are retained and shared boundaries are coincident.
    # These are skin patches, not standalone closed organ volumes.
    eyeL=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]
    eyeR=[263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466]
    upperL=[33,246,161,160,159,158,157,173,133];lowerL=[33,7,163,144,145,153,154,155,133]
    upperR=[263,466,388,387,386,385,384,398,362];lowerR=[263,249,390,373,374,380,381,382,362]
    fix=runpy.run_path("tools/face-reconstruction/p390_face_fix.py")
    p391=runpy.run_path("tools/face-reconstruction/p391_quality.py")
    globes=fix["eyes"](headV,lm3,lm,h,upperL,lowerL,upperR,lowerR,N,O,material)
    lipU=[61,185,40,39,37,0,267,269,270,409,291,308,415,310,311,312,13,82,81,80,191,78]
    lipD=[61,146,91,181,84,17,314,405,321,375,291,308,324,318,402,317,14,87,178,88,95,78]
    nose=[1,2,4,5,6,19,94,97,98,327,326,168,195,197,64,294,49,279,48,278,115,344,220,440]
    region_ids={"lid_upper_L":upperL,"lid_lower_L":lowerL,"lid_upper_R":upperR,"lid_lower_R":lowerR,"lip_upper":lipU,"lip_lower":lipD,"nose":nose}
    source_ranges={};region_centers={}
    for k,ids in region_ids.items():
        pts=lm3[ids];source_ranges[k]={"native_points":lm[ids,:2].tolist(),"native_width_px":float(np.ptp(lm[ids,0])),"native_height_px":float(np.ptp(lm[ids,1])),"depth_inferred":True}
        region_centers[k]=cKDTree(pts)
    cent=np.array([headV[list(f)].mean(axis=0) for f in headF]);label=np.full(len(headF),"skin",object)
    # Limit patch masks to the face, so backside or inner-mouth faces
    # cannot be selected by an image-plane bounding box alone.
    thresholds={"lid_upper_L":.014,"lid_lower_L":.014,"lid_upper_R":.014,"lid_lower_R":.014,"lip_upper":.019,"lip_lower":.019,"nose":.027}
    bestd=np.full(len(cent),np.inf)
    for k,tree0 in region_centers.items():
        d=tree0.query(cent)[0]/thresholds[k]
        ok=(d<1)&(d<bestd)&(cent[:,1]<.035)
        label[ok]=k;bestd[ok]=d[ok]
    # Ear skin patches: use measured lateral extent and ear region from
    # the actual generic head. Boundaries are approximate pending ear trace.
    for side,sgn in (("L",-1),("R",1)):
        x=sgn*cent[:,0];z=cent[:,2]
        ear=(x>np.quantile(abs(headV[:,0]),.90))&(z>target[152,1]+.06)&(z<target[168,1]+.045)&(cent[:,1]>-.035)
        label[ear]="ear_"+side
    ear_faces={side:[headF[j] for j in np.flatnonzero(label=="ear_"+side)] for side in ("L","R")}
    # Create a genuine narrow oral slit through the visible lip contact
    # surface, not an extra painted patch. Remove only source-local faces.
    inner_upper=[61,78,191,80,81,82,13,312,311,310,415,308,291]
    inner_lower=[61,78,95,88,178,87,14,317,402,318,324,308,291]
    def curve_at(ids,x):
        arr=target[ids];order=np.argsort(arr[:,0])
        return np.interp(x,arr[order,0],arr[order,1])
    left=float(min(target[61,0],target[291,0]));right=float(max(target[61,0],target[291,0]))
    midx=(left+right)/2;half=(right-left)/2
    def slit_mid(x):return .5*(curve_at(inner_upper,x)+curve_at(inner_lower,x))
    mouth_y=float(lm3[[13,14,78,308],1].mean())
    centx=cent[:,0];cf=np.clip(1-((centx-midx)/max(half,1e-6))**2,0,1)
    contact=slit_mid(centx)
    band=(abs(cent[:,2]-contact)<(.0025+.0020*cf))&(cf>.12)&(cent[:,1]<mouth_y+.035)&(cent[:,1]>mouth_y-.025)&np.isin(label,["lip_upper","lip_lower","skin"])
    label[band]="oral_slit_removed"
    removed=int(band.sum())
    A["oral_slit"]={"removed_contact_faces":removed,"width":float(right-left),"depth_inferred":True,"passed":removed>=3}
    # Identify actual cut boundary vertices, independently of the region
    # labels, so upper/lower contact edges can move apart without averaging.
    edge_count={}
    for j,face in enumerate(headF):
        for i,u in enumerate(face):
            v1=face[(i+1)%len(face)];k=tuple(sorted((u,v1)))
            e=edge_count.setdefault(k,[0,0]);e[int(band[j])]+=1
    slit_boundary=sorted({i for k,e in edge_count.items() if e[0]>0 and e[1]>0 for i in k})
    A["oral_slit"]["boundary_vertices"]=len(slit_boundary)
    seam_mid=slit_mid(headV[:,0]);side_of_lip=np.where(headV[:,2]>=seam_mid,1.,-1.)
    mouth_weight=np.exp(-((headV[:,1]-mouth_y)/.040)**2)*np.clip(1-((headV[:,0]-midx)/max(half*1.12,1e-5))**2,0,1)
    close_weight=np.exp(-((headV[:,2]-seam_mid)/.023)**2)*mouth_weight
    # Morph displacement is computed on the complete mesh before splitting
    # so every shared boundary uses precisely the same displacement.
    stable=[1,4,6,33,133,263,362,168,197,234,454,10]
    groups={
      "mouth":sorted(set(lipU+lipD+[13,14,17,0,61,291,78,308,152,199,175,200])),
      "eyes":sorted(set(eyeL+eyeR)),
      "brows":[70,63,105,66,107,55,65,52,53,46,336,296,334,293,300,285,295,282,283,276],
      "cheek":[50,101,205,187,123,116,280,330,425,411,352,345,206,426,216,436]}
    actions={"joy":"expr_joy","anger":"expr_anger","sadness":"expr_sadness","fun":"expr_fun","surprise":"expr_surprise","confusion":"expr_confusion","shy":"expr_shy","resolve":"expr_resolve",**{k:"viseme_"+k for k in "AIUEO"}}
    def align(a):
        # Fit a 2D similarity from relatively stable points. No full face
        # affine warp that would erase the desired facial movement.
        x=a[stable,:2];y=lm[stable,:2];xm=x.mean(axis=0);ym=y.mean(axis=0)
        u,s,vt=np.linalg.svd((x-xm).T@(y-ym));r=u@vt
        if np.linalg.det(r)<0:u[:,-1]*=-1;r=u@vt
        scale=float(np.sum(s)/max(1e-9,np.sum((x-xm)**2)))
        return (a[:,:2]-xm)@r*scale+ym,float(np.sqrt(np.mean(np.sum(((x-xm)@r*scale+ym-y)**2,axis=1))))
    morphs={};action_records={}
    allids=sorted(set(sum(groups.values(),[])))
    for name,cell in actions.items():
        if not D.get(cell,{}).get("detected"):
            action_records[name]={"passed":False,"reason":"source landmark detection failed"};continue
        a=np.array(D[cell]["points"]);aligned,err=align(a)
        delta=(aligned-lm[:,:2])/h;delta[:,1]*=-1
        use=groups["mouth"] if name in "AIUEO" and len(name)==1 else allids
        # Use smooth compact local transfer, preserving the skull and seam.
        pts=lm3[use];d=delta[use];mag=np.linalg.norm(d,axis=1);d*=np.minimum(1,.10/np.maximum(mag,1e-8))[:,None]
        ds,ids=cKDTree(pts).query(headV,k=min(12,len(pts)));weights=np.exp(-.5*(ds/.028)**2)
        move=np.sum(d[ids]*weights[:,:,None],axis=1)/np.maximum(weights.sum(axis=1),.25)[:,None]
        disp=np.zeros_like(headV);disp[:,0]=move[:,0];disp[:,2]=move[:,1]
        # An inferred jaw recession for opening, only around lower mouth.
        gap=(aligned[14,1]-aligned[13,1]-(lm[14,1]-lm[13,1]))/h
        if gap>0:
            lower=np.exp(-((headV[:,0]-lm3[152,0])/.10)**2-((headV[:,2]-lm3[152,2])/.065)**2-((headV[:,1]-lm3[152,1])/.09)**2)
            disp[:,1]+=.16*gap*lower
        # Source-normalized inner lip separation, applied to real upper
        # and lower contact vertices separately. The old weighted average
        # collapsed the opening into a nearly closed mouth.
        if name in ("A","I","U","E","O","fun","surprise"):
            ax=(aligned[:,0]-cx)/h;az=1-(aligned[:,1]-top)/h
            acx=float((ax[61]+ax[291])/2);ahalf=max(.005,float(abs(ax[291]-ax[61])/2))
            u=np.clip((headV[:,0]-midx)/max(half,1e-6),-1,1)
            newx=acx+u*ahalf
            def acurve(ids):
                xx=ax[ids];yy=az[ids];order=np.argsort(xx)
                return np.interp(newx,xx[order],yy[order])
            au=acurve(inner_upper);al=acurve(inner_lower)
            # Keep the lower jaw continuous and move it with the lower lip.
            expected=np.maximum(0,au-al)
            newz=np.where(side_of_lip>0,au,al)
            oldz=np.where(side_of_lip>0,curve_at(inner_upper,headV[:,0]),curve_at(inner_lower,headV[:,0]))
            localdz=np.clip(newz-oldz,-.085,.035)
            wlocal=np.clip(close_weight*1.25,0,1)
            disp[:,2]=(1-wlocal)*disp[:,2]+wlocal*localdz
            disp[:,0]=(1-wlocal)*disp[:,0]+wlocal*np.clip(newx-headV[:,0],-.035,.035)
            if slit_boundary:
                si=np.array(slit_boundary,int);disp[si,2]=localdz[si];disp[si,0]=np.clip(newx[si]-headV[si,0],-.035,.035)
            chinfall=float(np.clip((aligned[152,1]-lm[152,1])/h,0,.065))
            jaw_w=np.exp(-((headV[:,0]-midx)/.13)**2-((headV[:,2]-lm3[152,2])/.075)**2-((headV[:,1]-lm3[152,1])/.11)**2)
            disp[:,2]-=.55*chinfall*jaw_w*(1-wlocal)
            # Record 65 cross sections of the inner opening and outer lip
            # thickness. At the actual slit edge, use absolute target
            # height rather than a displacement from an assumed old edge.
            if slit_boundary:
                si=np.array(slit_boundary,int)
                disp[si,2]=np.clip(newz[si]-headV[si,2],-.085,.045)
            xx=np.linspace(acx-ahalf,acx+ahalf,65)
            def measure_curve(ids):
                order=np.argsort(ax[ids]);return np.interp(xx,ax[ids][order],az[ids][order])
            up=measure_curve(inner_upper);dn=measure_curve(inner_lower)
            top_lip=measure_curve([61,185,40,39,37,0,267,269,270,409,291])
            bot_lip=measure_curve([61,146,91,181,84,17,314,405,321,375,291])
            dims["mouth"][name]={"columns_x":xx.tolist(),"upper_inner_z":up.tolist(),"lower_inner_z":dn.tolist(),"opening_height":np.maximum(0,up-dn).tolist(),"upper_lip_thickness":np.maximum(0,top_lip-up).tolist(),"lower_lip_thickness":np.maximum(0,dn-bot_lip).tolist(),"width":float(2*ahalf),"inferred_depth":True}
            (O/"source_dimensions.json").write_text(json.dumps(dims,indent=2))
            A.setdefault("mouth_targets",{})[name]={"center_opening":float(max(0,az[13]-az[14])),"source_width":float(2*ahalf),"inner_polygon":[[float(ax[i]),float(az[i])] for i in inner_upper+inner_lower[::-1]]}
        # Protect the fixed cervical interface.
        seam=base["head_neck"].get("seam_z",.12)
        disp=fix["smooth_morph"](headV,headF,disp,slit_boundary,seam)
        maximum=float(np.max(np.linalg.norm(disp,axis=1)));valid=bool(maximum>.0005 and np.isfinite(disp).all() and err/h<.10)
        action_records[name]={"source_cell":cell,"stable_alignment_error_native_px":err,"max_displacement":maximum,"passed":valid,"source_depth_inferred":True}
        if valid:morphs[name]=disp
    # Individual and bilateral eyelid closure, fitted to the actual repositioned globes.
    for side,upper,lower in (("L",upperL,lowerL),("R",upperR,lowerR)):
        disp=fix["blink"](headV,lm3,upper,lower,globes[side])
        morphs["blink_"+side]=disp
        action_records["blink_"+side]={"passed":bool(np.max(abs(disp))>.0001),"source":"globe constrained lid closure candidate"}
    morphs["blink"]=morphs["blink_L"]+morphs["blink_R"]
    action_records["blink"]={"passed":True,"source":"viewer-compatible bilateral closure"}
    A["expression_mesh_correction"]=p393["smooth_expression_mesh"](headV,headF,morphs,lm3,slit_boundary,float(base["head_neck"]["seam_z"]),O);save()
    eyeweight=np.clip(np.linalg.norm(morphs["blink"],axis=1)/.015,0,1)
    for n in ("joy","anger","sadness","fun","A","I","U","E","O"):
        if n in morphs:morphs["blink_fix_"+n]=-morphs[n]*eyeweight[:,None]
    # Speech override cancels the oral/jaw component of EVERY emotion,
    # while retaining brow, eye, and upper cheek identity. Generate the
    # same correction on the continuous source mesh before splitting.
    p391["close_mouth"](headV,morphs,slit_boundary,midx,half,slit_mid,mouth_y)
    # Close the actual three-dimensional contact boundary, not merely its
    # vertical image projection. Equal x samples use the same depth curve.
    si=np.asarray(slit_boundary,int)
    assert len(si)>=6,"insufficient real lip boundary"
    upper_ids=si[side_of_lip[si]>0];lower_ids=si[side_of_lip[si]<0]
    assert len(upper_ids)>=2 and len(lower_ids)>=2,"both lip edges required"
    def edge_depth(ids,x):
        s=ids[np.argsort(headV[ids,0])]
        return np.interp(x,headV[s,0],headV[s,1])
    x=headV[:,0];mid=slit_mid(x)
    contact_depth=.5*(edge_depth(upper_ids,x)+edge_depth(lower_ids,x))
    weight=np.exp(-((headV[:,2]-mid)/.020)**2-((headV[:,1]-mouth_y)/.035)**2)
    weight*=np.clip(1-((x-midx)/max(half*1.1,1e-6))**2,0,1)
    weight[si]=1.
    # Shared 3D curve, including depth, with subpixel contact compression
    # rather than a black painted hole or hiding oral meshes.
    target_z=mid-side_of_lip*.00035*weight
    morphs["M"][:,2]=(target_z-headV[:,2])*weight
    morphs["M"][:,1]=(contact_depth-headV[:,1])*weight
    morphs["M"][si,2]=target_z[si]-headV[si,2]
    morphs["M"][si,1]=contact_depth[si]-headV[si,1]
    # Diffuse the displacement around the exact contact rim instead of
    # collapsing individual neighbor vertices into a ragged lip edge.
    edges=np.array(sorted({tuple(sorted((u,f[(j+1)%len(f)]))) for f in headF for j,u in enumerate(f)}),int)
    ea=np.r_[edges[:,0],edges[:,1]];eb=np.r_[edges[:,1],edges[:,0]]
    deg=np.maximum(1,np.bincount(ea,minlength=len(headV)))[:,None]
    boundary_dist=cKDTree(headV[si]).query(headV)[0]
    relax=np.clip((.025-boundary_dist)/.020,0,1)
    relax[si]=0.
    D0=morphs["M"].copy()
    for _ in range(14):
        mean=np.zeros_like(D0);np.add.at(mean,ea,morphs["M"][eb]);mean/=deg
        morphs["M"]+=.45*relax[:,None]*(mean-morphs["M"])
        morphs["M"][si]=D0[si]
    A["closure_contact"]={"upper_boundary_vertices":int(len(upper_ids)),"lower_boundary_vertices":int(len(lower_ids)),"shared_depth_curve":True,"contact_compression_head_units":.00035,"rim_displacement_relaxation_steps":14}
    lippts=lm3[groups["mouth"]]
    dd=cKDTree(lippts).query(headV)[0]
    oral_weight=np.clip((.115-dd)/.075,0,1)
    jawdist=cKDTree(lm3[[152,172,136,150,149,176,148,377,400,378,379,365,397]]).query(headV)[0]
    jawweight=np.clip((.085-jawdist)/.05,0,1)
    # Restrict speech override to lower face; preserve expression above it.
    lower=np.clip((float(np.mean(lm3[[33,133,263,362],2]))-.025-headV[:,2])/.08,0,1)
    speech_weight=np.maximum(oral_weight,jawweight)*lower
    speech_weight=speech_weight*speech_weight*(3-2*speech_weight)
    cervical=np.clip((headV[:,2]-float(base["head_neck"]["seam_z"]))/.10,0,1)
    speech_weight*=cervical*cervical*(3-2*cervical)
    speech_weight[np.asarray(slit_boundary,int)]=1.
    for emo in ("joy","anger","sadness","fun","surprise","confusion","shy","resolve"):
        if emo not in morphs:continue
        morphs["speech_fix_"+emo]=-morphs[emo]*speech_weight[:,None]
        morphs["close_"+emo]=morphs["speech_fix_"+emo].copy()
    # Smooth jaw displacement across its boundary on the welded topology,
    # retaining measured lip edge and zero displacement at the neck seam.
    A["speech_morph_contract"]={"emotion_keys":[n for n in actions if "speech_fix_"+n in morphs],"vowels":list("AIUEO"),"closure":"M","runtime":"emotion + speech_fix_emotion + normalized visemes; M fills nonvowel/rest weight","audio_alignment_verified":False}
    save()
    oldmat=list(head.data.materials);uv=head.data.uv_layers.active
    uvdata=[tuple(x.uv) for x in uv.data] if uv else None
    mats=[p.material_index for p in head.data.polygons]
    original_normals=[tuple(v.normal) for v in head.data.vertices]
    loopids=[list(p.loop_indices) for p in head.data.polygons]
    pieces={};part_items=[]
    # No overlapping duplicate facial patches: each original polygon is
    # assigned exactly once, and all morphs share original vertex indices.
    for k in ("skin",*region_ids,"ear_L","ear_R"):
        fs=np.flatnonzero(label==k)
        if not len(fs):
            A["parts"][k]={"passed":False,"reason":"no assigned surface faces"};continue
        ids=sorted(set(i for j in fs for i in headF[j]));mapping={i:j for j,i in enumerate(ids)}
        faces=[tuple(mapping[i] for i in headF[j]) for j in fs]
        ob=mesh("Character_"+k,headV[ids],faces)
        for m in oldmat:ob.data.materials.append(m)
        nu=ob.data.uv_layers.new(name="Original skin UV") if uvdata else None
        for p,j in zip(ob.data.polygons,fs):
            p.material_index=mats[j]
            if nu:
                for li,oi in zip(p.loop_indices,loopids[j]):nu.data[li].uv=uvdata[oi]
        ob.data.normals_split_custom_set_from_vertices([original_normals[i] for i in ids])
        ob.shape_key_add(name="Basis")
        for name,disp in morphs.items():
            kb=ob.shape_key_add(name=name)
            for i,p in enumerate(kb.data):p.co=Vector(headV[ids[i]]+disp[ids[i]])
        pieces[k]=(ob,ids)
        A["parts"][k]={"vertices":len(ids),"faces":int(len(fs)),"bbox":np.ptp(headV[ids],axis=0).tolist(),"source_dimensions":source_ranges.get(k),"type":"independent open skin topology patch","passed":bool(len(fs)>=3)}
    bpy.data.objects.remove(head,do_unlink=True)
    # Verify every seam, including each morph, using exact shared indices.
    seen={};gap=0.;morphgap=0.;shared=0
    for k,(ob,ids) in pieces.items():
        for j,i in enumerate(ids):
            if i in seen:
                other,oi=seen[i];gap=max(gap,(ob.data.vertices[j].co-other.data.vertices[oi].co).length);shared+=1
                for name in morphs:
                    morphgap=max(morphgap,(ob.data.shape_keys.key_blocks[name].data[j].co-other.data.shape_keys.key_blocks[name].data[oi].co).length)
            else:seen[i]=(ob,j)
    A["patch_assy"]={"original_faces":len(headF),"intentional_oral_slit_removed_faces":removed,"assigned_faces":int(sum(v["faces"] for v in A["parts"].values() if "faces" in v)),"shared_vertex_checks":shared,"neutral_max_gap":gap,"morph_max_gap":morphgap,"passed":bool(gap<1e-6 and morphgap<1e-6 and shared>0 and sum(v["faces"] for v in A["parts"].values() if "faces" in v)+removed==len(headF))}
    A["actions"]=action_records;stage("independent_skin_patches")
    A["continuous_skin"]=fix["weld_skin"](pieces,neck,morphs,mesh,O);save()
    A["inner_lip_surface"]=build_inner_lip_surface(headV,headF,edge_count,band,morphs,side_of_lip,slit_mid,oldmat,uvdata,loopids,mats,mesh,O);save()
    skin=bpy.data.objects["Character_skin_continuous"]
    A["neck_surface"]=rebuild_neck_surface(skin,views,float(base["head_neck"]["seam_z"]),float(target[152,1]),render,material,montage,O);save()
    A["ear_texture"]=earfix["repair_texture"](skin,views,render,montage,O);save()
    # Inner mouth, teeth and tongue are inferred from native lip aperture,
    # not a second painted mouth over the original face.
    lipc=lm3[[13,14]].mean(axis=0);mouthw=float(abs(target[291,0]-target[61,0]));mouthh=max(.008,float(abs(target[14,1]-target[13,1])))
    oral=material("Oral mucosa",(.12,.027,.034));tooth=material("Tooth enamel",(.86,.81,.70));tongue=material("Tongue",(.42,.12,.15))
    def sphere(name,center,scale,mat):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=20,location=tuple(center));o=bpy.context.object;o.name=name;o.scale=scale
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(mat)
        for p in o.data.polygons:p.use_smooth=True
        return o
    cavity=sphere("Character_oral_cavity",(lipc[0],lipc[1]+.047,lipc[2]),(mouthw*.49,.032,max(.032,mouthh*.90)),oral)
    # Two arches, each with separate teeth within the oral cavity.
    # Depth, teeth count visible and occlusion cannot be verified in the
    # low-resolution source, so mark as inferred and review-only.
    teeth=[]
    for row,sgn in (("upper",1),("lower",-1)):
        for i in range(8):
            u=(i-3.5)/4.;x=lipc[0]+u*mouthw*.43;y=lipc[1]+.034+.018*u*u;z=lipc[2]+sgn*.010
            o=sphere("Character_teeth_"+row+"_"+str(i+1),(x,y,z),(mouthw*.048,.007,.0075 if row=="upper" else .006),tooth);teeth.append(o)
    t=sphere("Character_tongue",(lipc[0],lipc[1]+.042,lipc[2]-.015),(mouthw*.30,.024,.009),tongue)
    for ob in [cavity,t]+teeth:
        ob.shape_key_add(name="Basis")
        for name,disp in morphs.items():
            kb=ob.shape_key_add(name=name);dy=float(np.mean(disp[cKDTree(headV).query(lm3[[14,17,152]],k=4)[1],2]))
            # Upper teeth remain attached to the maxilla. In closure
            # reserve actual depth behind the measured inner lip contact;
            # never toggle or scale the oral structures out of existence.
            zmove=0. if "_upper_" in ob.name else dy*(.5 if ob==cavity else 1.)
            for p,vv0 in zip(kb.data,ob.data.vertices):
                co=vv0.co+Vector((0,0,zmove))
                if name=="M":
                    world=ob.matrix_world@co
                    depth=float(.5*(edge_depth(upper_ids,world.x)+edge_depth(lower_ids,world.x)))+.011
                    if world.y<depth:
                        world.y=depth
                        co=ob.matrix_world.inverted()@world
                p.co=co
    A["parts"]["oral_cavity"]={"passed":True,"type":"inferred interior","native_mouth_width_px":mouthw*h,"native_opening_height_px":mouthh*h}
    A["parts"]["teeth"]={"passed":True,"count":len(teeth),"type":"provisional dental arches, not verified against source"}
    A["parts"]["tongue"]={"passed":True,"type":"inferred interior"}
    # Brows and lashes are separate slender curves fitted to actual
    # surface landmarks. Convert to mesh for GLB export.
    browmat=material("Brow hair",(.075,.047,.035));lashmat=material("Lashes",(.026,.020,.018))
    def strand(name,pts,radii,mat):
        curve=bpy.data.curves.new(name,"CURVE");curve.dimensions="3D";curve.resolution_u=8;curve.bevel_depth=.001;curve.bevel_resolution=2
        sp=curve.splines.new("POLY");sp.points.add(len(pts)-1)
        for p,v,r in zip(sp.points,pts,radii):p.co=(*v,1);p.radius=float(r)
        ob=bpy.data.objects.new(name,curve);scene.collection.objects.link(ob);curve.materials.append(mat)
        bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob;bpy.ops.object.convert(target="MESH")
        ob=bpy.context.object
        # Transfer face displacement to each new attachment vertex.
        v=np.array([tuple(x.co) for x in ob.data.vertices]);ds,ix=cKDTree(headV).query(v,k=4);w=1/np.maximum(ds,1e-5);w/=w.sum(axis=1,keepdims=True)
        ob.shape_key_add(name="Basis")
        for name,disp in morphs.items():
            kb=ob.shape_key_add(name=name);mv=np.sum(disp[ix]*w[:,:,None],axis=1)
            for p,b,d in zip(kb.data,v,mv):p.co=Vector(b+d)
        return ob
    for side,brows,upper in (("L",[70,63,105,66,107],upperL),("R",[300,293,334,296,336],upperR)):
        p=lm3[brows].copy();p[:,1]-=.0018;ob=strand("Character_brow_"+side,p,[.3,1.6,2.2,1.4,.25],browmat)
        A["parts"]["brow_"+side]={"passed":True,"vertices":len(ob.data.vertices),"type":"source landmark curve, not individual hairs"}
        p=lm3[upper].copy();p[:,1]-=.0015;ob=strand("Character_lash_"+side,p,[.25]+[.85]*(len(p)-2)+[.25],lashmat)
        A["parts"]["lash_"+side]={"passed":True,"vertices":len(ob.data.vertices),"type":"source landmark curve, not individual lashes"}
    stage("oral_brows_lashes")
    # Save actual facial assembly before the independent hair stage.
    if not fast:
        export("face_parts_INCOMPLETE")
        render("face_parts_front.jpg");render("face_parts_side.jpg",90)
    hair=None;hair_parts=[];hair_rig=None;hair_chains={}
    def hide_hair(state):
        for ob in hair_parts:ob.hide_render=state
    try:
        # Hair: carve a volumetric silhouette hull from the original multi-view
        # hair crops, with head geometry excluded from the interior. Use the
        # two reliable face-aligned views, and additional views when registered.
        hairdata=p393["register"](views,headV,O,montage,D)
        A["p397_ai_original"]=json.loads(Path("work/p397_ai/ai_audit.json").read_text());save()
        hair_parts,movable,records=p393["build"](headV,headF,skin,hairdata,views,mesh,material,O,montage,lm3,ear_faces)
        assert len(hair_parts)>=15,"required independent hair parts missing"
        hair=hair_parts[0]
        A["parts"]["hair"]={"passed":True,"type":"continuous groom surface, overlapping curved locks, exported normal maps from original full portraits","parts":len(hair_parts)}
        A["hair_part_dimensions"]=records
        bend_parts={n:[g for g in records[n].get("guide_measurements",[]) if "sharp_turns_over_80" in g] for n in records if n.startswith(("ear_cover_","ear_back_"))}
        A["ear_guide_curvature"]={"parts":{n:{"guides":len(gs),"sharp_turns":sum(g["sharp_turns_over_80"] for g in gs),"max_turn":max((g["max_turn_degrees"] for g in gs),default=0.)} for n,gs in bend_parts.items()},"passed_proxy":bool(len(bend_parts)==4 and all(gs and all(g["sharp_turns_over_80"]==0 for g in gs) for gs in bend_parts.values()))}
        (O/"p398_ear_guide_curvature.json").write_text(json.dumps(A["ear_guide_curvature"],indent=2));save()
        A["hair_collision"]={"parts":{n:r.get("collision",{}) for n,r in records.items()},"continuous_depth_field":False}
        A["hair_regression"]=p393["regression"](hair_parts,hairdata,views,scene,render,material,montage,O)
        # The groom is constructed against its source boundary, not carved after assembly.
        A["groom_components"]=p393["inspect_groom_components"](hair_parts,O);save()
        hair_rig,hair_chains=p393["rig"](hair_parts,movable,scene)
        A["hair_bones"]={"chains":len(hair_chains),"bones":1+3*len(hair_chains),"physics_verified":False}
        A["modular_hair"]=modular_hair_quality(hair_parts,movable,scene,render,montage,O,hair_rig,hair_chains,views);save()
        A["ear_coverage"]=ear_render_quality(hair_parts,views,scene,render,material,montage,O);save()
        # Final overlap failure: allow one bounded mesh regression, preserving
        # all parts. Verify actual renders and collision/sway again, rollback
        # if the measured score or clearance gets worse.
        if not A["ear_coverage"]["passed_proxy"]:
            before=A["ear_coverage"];old_hair=A["modular_hair"]
            backup={ob.name:np.array([tuple(x.co) for x in ob.data.vertices]) for ob in hair_parts}
            def ear_score(rec):return min((x.get("agreement_on_observed_pixels",0.) for x in rec["views"].values()),default=0.)
            p393["fit_observed_ear_boundaries"](hair_parts,views,O)
            trial=ear_render_quality(hair_parts,views,scene,render,material,montage,O)
            accepted=False
            if ear_score(trial)>ear_score(before):
                check=modular_hair_quality(hair_parts,movable,scene,render,montage,O,hair_rig,hair_chains,views)
                trial=ear_render_quality(hair_parts,views,scene,render,material,montage,O)
                accepted=bool(check["passed_proxy"] and ear_score(trial)>ear_score(before) and all(trial["views"][n].get("agreement_on_observed_pixels",0.)>=x.get("agreement_on_observed_pixels",0.)-.002 for n,x in before["views"].items()))
            if accepted:
                A["ear_coverage"]=trial;A["modular_hair"]=check
            else:
                for ob in hair_parts:
                    for x,p in zip(ob.data.vertices,backup[ob.name]):x.co=Vector(p)
                    ob.data.update()
                A["modular_hair"]=modular_hair_quality(hair_parts,movable,scene,render,montage,O,hair_rig,hair_chains,views)
                A["ear_coverage"]=ear_render_quality(hair_parts,views,scene,render,material,montage,O)
            A["final_ear_regression"]={"before":ear_score(before),"trial":ear_score(trial),"retained":ear_score(A["ear_coverage"]),"accepted":accepted}
            save()
        A["frontal_hairline"]=frontal_hairline_quality(hair_parts,hairdata,views,lm3,scene,render,material,montage,O);save()
        A["hair_source_evidence"]={"explicit_hair_only":False,"original_full_portraits_only":True,"observed_azimuth_fraction":0.0}
        A["hair_stage_regression"]={}
        stage("hair")
    except Exception as exc:
        A["parts"]["hair"]={"passed":False,"reason":str(exc)};A["errors"].append("hair: "+str(exc));save();traceback.print_exc()
    assert hair is not None and hair_parts and A["parts"]["hair"]["passed"],"hair assembly failed"
    A["speech_quality"]=speech_pose_review(skin,scene,render,material,montage,O,morphs);save()
    if fast:
        finalize_animation(scene,morphs,hair_rig,hair_chains)
        A["status"]="candidate_unverified";A["final_tests"]="hair_review_only_full_face_tests_not_run";A["quality_pass"]=False;save();return
    # Preserve a fully animated unapproved candidate before expensive FULL
    # inspection. No test failure or timeout may imply release approval.
    finalize_animation(scene,morphs,hair_rig,hair_chains)
    stage("full_checkpoint_exported")
    # The keyframe timeline starts at zero; detach actions during manual
    # pose inspection so dependency-graph updates cannot overwrite morphs.
    animation_bindings=[]
    for ob in scene.objects:
        ids=[ob]
        if ob.type=="MESH" and ob.data.shape_keys:ids.append(ob.data.shape_keys)
        for datablock in ids:
            ad=datablock.animation_data
            if ad is not None and ad.action is not None:
                animation_bindings.append((ad,ad.action));ad.action=None
    A["hair360"]=p391["hair360"](hair_parts,{d["name"]:d for d in hairdata},views,scene,render,material,montage,O);stage("hair360_rendered")
    # Actual source comparison and render montage.
    items=[]
    for n,a,e in (("front",0,0),("left45",45,0),("left90",90,0),("back",180,0),("right90",270,0),("right45",315,0),("top",0,89),("bottom",0,-89)):
        items.append((render("complete_"+n+".jpg",a,e),n))
        montage(items,"complete_texture_review.jpg")
    if hair is not None:
        # Hair-only review from all angles.
        hidden=[]
        for ob in scene.objects:
            if ob.type=="MESH" and ob not in hair_parts:hidden.append(ob);ob.hide_render=True
        hi=[]
        for n,a in (("front",0),("left45",45),("left90",90),("back",180),("right90",270)):
            hi.append((render("hair_only_"+n+".jpg",a,kind="TEXTURE"),n))
            montage(hi,"hair_review.jpg",cols=3)
        for ob in hidden:ob.hide_render=False
    # Actual hair coverage and assembled cranial silhouette. Source
    # hair-color segmentation remains a proxy, not strand ground truth.
    hair_measure={};hair_diag=[]
    if hair is not None and A["parts"].get("hair",{}).get("passed"):
        white_h=material("Hair diagnostic white",(1,1,1));black_h=material("Hair diagnostic black",(0,0,0))
        saved={}
        for ob in scene.objects:
            if ob.type=="MESH" and not ob.hide_render:
                saved[ob.name]=list(ob.data.materials)
                for i in range(len(ob.data.materials)):ob.data.materials[i]=white_h if ob in hair_parts and not ob.name.startswith("Character_hair_ribbon_") else black_h
        scene.world.color=(0,0,0)
        for hd in hairdata:
            n=hd["name"];v0=views[n];k=1.24*v0["h"]/512;sc=hd["scale"];off=hd["offset"]
            affine=(k/sc,0,(v0["cx"]-k*256-off[0])/sc,0,k/sc,(v0["q"]["top"]+v0["h"]/2-k*256-off[1])/sc)
            target_mask,_=p391["target_mask"](hd,v0)
            actual=np.asarray(render("hair_visible_mask_"+n+".png",hd["angle"],kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
            actual_rows=[];ref_rows=[];errors=[]
            for y in range(512):
                srcx=np.flatnonzero(target_mask[y]);gotx=np.flatnonzero(actual[y])
                if len(srcx):ref_rows.append([y,int(srcx.min()),int(srcx.max()),int(len(srcx))])
                if len(gotx):actual_rows.append([y,int(gotx.min()),int(gotx.max()),int(len(gotx))])
                if len(srcx)>3:errors.append(abs((int(gotx.max()-gotx.min()) if len(gotx) else 0)-int(srcx.max()-srcx.min()))/max(4,int(srcx.max()-srcx.min())))
            iou=float((actual&target_mask).sum()/max(1,(actual|target_mask).sum()))
            hair_measure[n]={"visible_mask_iou_proxy":iou,"row_span_mean_relative_error":float(np.mean(errors)) if errors else None,"source_rows":ref_rows,"model_rows":actual_rows}
            rgb=np.zeros((512,512,3),np.uint8);rgb[actual&target_mask]=[75,220,150];rgb[target_mask&~actual]=[255,70,70];rgb[actual&~target_mask]=[70,155,255]
            hair_diag.append((Image.fromarray(rgb),n+" hair proxy %.1f%%"%(100*iou)))
        scene.world.color=(.13,.13,.13)
        for name,ms in saved.items():
            for i,m in enumerate(ms):bpy.data.objects[name].data.materials[i]=m
        montage(hair_diag,"hair_dimension_review.jpg",cols=3)
        # Show native image and actual textured render at identical alignment.
        overlay=[]
        for hd in hairdata:
            n=hd["name"];v0=views[n];k=1.24*v0["h"]/512;sc=hd["scale"];off=hd["offset"]
            af=(k/sc,0,(v0["cx"]-k*256-off[0])/sc,0,k/sc,(v0["q"]["top"]+v0["h"]/2-k*256-off[1])/sc)
            ref=Image.fromarray(hd["rgb"]).convert("RGB").transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.BICUBIC)
            actual=render("hair_final_overlay_"+n+".jpg",hd["angle"],flat=True)
            overlay.extend([(ref,n+" source"),(actual,n+" actual")]+[(Image.blend(ref,actual,t),str(int(t*100))+"% model") for t in (.25,.50,.75)])
            montage(overlay,"hair_transparent_review.jpg",cols=5,cell=280)
    (O/"actual_hair_dimensions.json").write_text(json.dumps(hair_measure,indent=2))
    A["hair_dimension_comparison"]={n:{k:v for k,v in d.items() if k not in ("source_rows","model_rows")} for n,d in hair_measure.items()};save()
    # Bald neutral render with hair hidden, source overlay and measured IoU.
    if hair is not None:hide_hair(True)
    over=[];metrics={}
    white=material("Diagnostic white",(1,1,1));saved={}
    for n,v0 in views.items():
        a=v0["a"];k=1.24*v0["h"]/512;tr=(k,0,v0["cx"]-k*256,0,k,v0["q"]["top"]+v0["h"]/2-k*256)
        ref=Image.open(N/("bald_"+n+".png")).convert("RGB").transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.BICUBIC)
        got=render("bald_final_"+n+".jpg",a,flat=True)
        over.extend([(ref,n+" original"),(got,n+" actual"),(Image.blend(ref,got,.25),"25% model"),(Image.blend(ref,got,.5),"50% model"),(Image.blend(ref,got,.75),"75% model")]);montage(over,"transparent_bald_review.jpg",cols=5,cell=300)
        saved={}
        for ob in scene.objects:
            if ob.type=="MESH" and not ob.hide_render:
                saved[ob.name]=list(ob.data.materials)
                for i in range(len(ob.data.materials)):ob.data.materials[i]=white
        scene.world.color=(0,0,0)
        # render sets background mode, not world color.
        mi=render("mask_"+n+".png",a,kind="MATERIAL",flat=True)
        scene.world.color=(.13,.13,.13)
        for name,ms in saved.items():
            ob=bpy.data.objects[name]
            for i,m in enumerate(ms):ob.data.materials[i]=m
        mask=np.asarray(mi.convert("RGB")).max(axis=2)>127
        tgt=np.asarray(Image.fromarray(v0["q"]["mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        metrics[n]={"iou":float((mask&tgt).sum()/max(1,(mask|tgt).sum()))}
        # Rows of the real neck render in the same camera coordinates.
        neckrows=[]
        for z0 in stations:
            yy=int(round(256+(.5-z0)*512/1.24));yy=int(np.clip(yy,0,511))
            sx=np.flatnonzero(tgt[yy]);gx0=np.flatnonzero(mask[yy])
            if len(sx):
                sw=int(sx.max()-sx.min()+1);gw=int(gx0.max()-gx0.min()+1) if len(gx0) else 0
                neckrows.append({"z":float(z0),"source_width_render_px":sw,"actual_width_render_px":gw,"relative_error":abs(gw-sw)/sw})
        metrics[n]["neck_rows"]=neckrows
        metrics[n]["neck_mean_width_error"]=float(np.mean([d["relative_error"] for d in neckrows])) if neckrows else None

    A["actual_bald_silhouettes"]=metrics
    (O/"actual_neck_dimensions.json").write_text(json.dumps({n:d["neck_rows"] for n,d in metrics.items()},indent=2));stage("neutral_renders")
    black=material("Diagnostic black",(0,0,0));saved={}
    for ob in scene.objects:
        if ob.type=="MESH" and not ob.hide_render:
            saved[ob.name]=list(ob.data.materials)
            for i in range(len(ob.data.materials)):ob.data.materials[i]=white if ob.name.startswith("Character_eye_") else black
    scene.world.color=(0,0,0)
    eye_mask=np.asarray(render("visible_eye_mask.png",kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
    scene.world.color=(.13,.13,.13)
    for name,ms in saved.items():
        for i,m in enumerate(ms):bpy.data.objects[name].data.materials[i]=m
    eye_metrics={};refmask=Image.new("L",(512,512));dr=ImageDraw.Draw(refmask)
    for side,ids in (("L",eyeL),("R",eyeR)):
        d=ImageDraw.Draw(refmask)
        d.polygon([(float(256+target[i,0]*512/1.24),float(256+(.5-target[i,1])*512/1.24)) for i in ids],fill=255)
    rm=np.array(refmask)>127
    for side,sl in (("L",slice(0,256)),("R",slice(256,512))):
        g=eye_mask[:,sl];r=rm[:,sl]
        eye_metrics[side]={"visible_iou":float((g&r).sum()/max(1,(g|r).sum())),"actual_area_px":int(g.sum()),"reference_area_px":int(r.sum())}
    rgba=np.zeros((512,512,3),np.uint8);rgba[rm&eye_mask]=[80,230,150];rgba[rm&~eye_mask]=[255,75,75];rgba[eye_mask&~rm]=[70,155,255]
    Image.fromarray(rgba).save(O/"eye_aperture_review.jpg",quality=96)
    A["eye_aperture"]=eye_metrics;save()
    # Every detected action is rendered and exported as an actual shape-key
    # animation clip, not a source image or a label-only placeholder.
    animobs=[ob for ob in scene.objects if ob.type=="MESH" and ob.data.shape_keys and ob not in hair_parts]
    action_review=[]
    for name in actions:
        if name not in morphs:continue
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=1.
        pic=render("action_"+name+".jpg",center=(0,-.02,.60),zoom=.86)
        original=Image.open(N/(actions[name]+".png")).convert("RGB")
        action_review.extend([(original,name+" source"),(pic,name+" actual morph")]);montage(action_review,"expression_viseme_review.jpg",cols=4,cell=280)
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=0.
    blinkpics=[];blinkmetrics={}
    for name in ("blink_L","blink_R","blink"):
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=1.
        pic=render(name+".jpg",center=(0,-.02,.66),zoom=.62)
        blinkpics.append((pic,name))
        stored={}
        for ob in scene.objects:
            if ob.type=="MESH" and not ob.hide_render:
                stored[ob.name]=list(ob.data.materials)
                for i in range(len(ob.data.materials)):ob.data.materials[i]=white if ob.name.startswith("Character_eye_") else black
        closed=np.asarray(render(name+"_mask.png",kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
        for nm,ms in stored.items():
            for i,m in enumerate(ms):bpy.data.objects[nm].data.materials[i]=m
        blinkmetrics[name]={"visible_eye_px":int(closed.sum()),"neutral_visible_eye_px":int(eye_mask.sum()),"remaining_ratio":float(closed.sum()/max(1,eye_mask.sum()))}
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=0.
    montage(blinkpics,"p390_blink_review.jpg",cols=3)
    A["blink_metrics"]=blinkmetrics;(O/"p390_blink_metrics.json").write_text(json.dumps(blinkmetrics,indent=2));save()
    # Evaluate actual visible oral interior, not just the presence of
    # morph names. Render diagnostic white oral surfaces against black skin.
    mouthmetrics={};mouthitems=[]
    for name in "AIUEO":
        if name not in morphs or name not in A.get("mouth_targets",{}):continue
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=1.
        saved={}
        for ob in scene.objects:
            if ob.type=="MESH" and not ob.hide_render:
                saved[ob.name]=list(ob.data.materials)
                oralpart=ob.name.startswith(("Character_oral_","Character_teeth_","Character_tongue"))
                for i in range(len(ob.data.materials)):ob.data.materials[i]=white if oralpart else black
        scene.world.color=(0,0,0);got=np.asarray(render("mouth_mask_"+name+".png",kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
        scene.world.color=(.13,.13,.13)
        for objname,ms in saved.items():
            for i,m in enumerate(ms):bpy.data.objects[objname].data.materials[i]=m
        ref=Image.new("L",(512,512));d=ImageDraw.Draw(ref)
        d.polygon([(float(256+x*512/1.24),float(256+(.5-z)*512/1.24)) for x,z in A["mouth_targets"][name]["inner_polygon"]],fill=255)
        expected=np.array(ref)>127
        iou=float((got&expected).sum()/max(1,(got|expected).sum()))
        def aperture_columns(mask):
            out=[]
            for xx in np.flatnonzero(mask.any(axis=0)):
                yy=np.flatnonzero(mask[:,xx]);out.append([int(xx),int(yy.min()),int(yy.max()),int(len(yy))])
            return out
        mouthmetrics[name]={"actual_open_pixels":int(got.sum()),"source_open_pixels":int(expected.sum()),"visible_mouth_iou":iou,"actual_columns_x_top_bottom_count":aperture_columns(got),"source_columns_x_top_bottom_count":aperture_columns(expected)}
        diag=np.zeros((512,512,3),np.uint8);diag[got&expected]=[70,230,150];diag[expected&~got]=[255,70,70];diag[got&~expected]=[70,155,255]
        mouthitems.extend([(render("mouth_actual_"+name+".jpg",center=(0,-.02,.47),zoom=.55),name+" actual"),(Image.fromarray(diag),name+" IoU %.1f%%"%(100*iou))])
        montage(mouthitems,"mouth_aperture_review.jpg",cols=4,cell=300)
        if name=="A":
            if hair is not None:hide_hair(False)
            aa=[]
            for n,ang in (("front",0),("left45",45),("left90",90),("right45",315)):
                aa.append((render("open_with_hair_"+n+".jpg",ang),n+" actual A"))
                montage(aa,"open_with_hair_review.jpg",cols=4)
            if hair is not None:hide_hair(True)
        for ob in animobs:
            kb=ob.data.shape_keys.key_blocks.get(name)
            if kb:kb.value=0.
    A["mouth_aperture"]=mouthmetrics
    (O/"actual_mouth_dimensions.json").write_text(json.dumps(mouthmetrics,indent=2));save()
    if hair is not None:hide_hair(False)
    A["combined_pose_audit"]=p391["pose_metrics"](skin,morphs,O,scene,render,montage,material,N,actions,D);save()
    for ad,action in animation_bindings:ad.action=action
    scene.frame_set(1)
    export("complete_candidate_INCOMPLETE");stage("full_inspection_completed")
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
