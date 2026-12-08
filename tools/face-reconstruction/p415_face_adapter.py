"""P415: restore same-source P414 and execute face part/action stage only.
No old hair coordinates or synthesized expression references."""
from pathlib import Path
import json,shutil,hashlib,py_compile
D=Path("tools/face-reconstruction");N=Path("work/p360/native");S=Path("work/p412/native")
a=json.loads(Path("work/p379/audit.json").read_text())
i=json.loads(Path("work/p412/audit.json").read_text())
assert a["revision"]=="P414" and a["geometry_gate"] and a["p413_source_sha256"]==i["source_sha256"]
assert hashlib.sha256(Path("assets/face-jobs/lucia/lucia_6x6.webp").read_bytes()).hexdigest()==i["source_sha256"]
assert set(a["actual_render_silhouettes"])=={"front","left90","back","right90"} and min(x["iou"] for x in a["actual_render_silhouettes"].values())>=.9
assert all(v["used"] for v in a["camera_fit"].values())
for src,dst in {"hair_head_left_facing":"hair_left90","hair_head_right_facing":"hair_right90","hair_head_back":"hair_back","expression_joy":"expr_joy","expression_anger":"expr_anger","expression_sad":"expr_sadness","expression_surprise":"expr_surprise","expression_closed":"expr_closed",**{"viseme_"+x+"_candidate":"viseme_"+x for x in "AIUEO"}}.items():
    shutil.copyfile(S/(src+".png"),N/(dst+".png"))
def replace(p,old,new):
    s=p.read_text();assert s.count(old)==1,(p.name,old[:90],s.count(old));p.write_text(s.replace(old,new,1))
p=D/"p392_detect_actions.py"
replace(p,'names=["bald_front","bald_left45","bald_left90","bald_right90","hair_front","hair_left45","hair_left90","hair_right90"]+["expr_"+n for n in ("joy","anger","sadness","fun","surprise","confusion","shy","resolve")]+["viseme_"+n for n in "AIUEO"]','names=["bald_front","bald_left90","bald_right90","hair_front","hair_left90","hair_right90","expr_closed"]+["expr_"+n for n in ("joy","anger","sadness","surprise")]+["viseme_"+n for n in "AIUEO"]')
replace(p,'((640,24),(896,48),(512,12),(1024,48),(1280,64))','((640,24),(896,48),(512,12),(1024,48),(1280,64),(704,40),(768,36),(960,56),(1152,48),(1344,72))')
p=D/"p398_full_assembly.py"
replace(p,'A={"revision":"P398"','A={"revision":"P415"')
replace(p,'actions={"joy":"expr_joy","anger":"expr_anger","sadness":"expr_sadness","fun":"expr_fun","surprise":"expr_surprise","confusion":"expr_confusion","shy":"expr_shy","resolve":"expr_resolve",**{k:"viseme_"+k for k in "AIUEO"}}','actions={"joy":"expr_joy","anger":"expr_anger","sadness":"expr_sadness","surprise":"expr_surprise",**{k:"viseme_"+k for k in "AIUEO"}}')
# Preserve the P414 checkpoint and never import the obsolete groom.
s=p.read_text();marker='    hair=None;hair_parts=[];hair_rig=None;hair_chains={}'
assert s.count(marker)==1
s=s[:s.index(marker)]+'''    # Review actual generated facial parts before any hair work.
    A["p415_source_contract"]={"base_revision":"P414","source_sha256":base["p413_source_sha256"],"base_geometry_gate":True,"missing_expression_reference":["fun"],"viseme_labels_are_candidates":True,"hair_pending":True,"audio_sync_verified":False}
    A["speech_quality"]=speech_pose_review(skin,scene,render,material,montage,O,morphs);save()
    animobs=[o for o in scene.objects if o.type=="MESH" and o.data.shape_keys]
    def setpose(weights):
        for ob in animobs:
            for kb in list(ob.data.shape_keys.key_blocks)[1:]:kb.value=float(weights.get(kb.name,0.))
        bpy.context.view_layer.update()
    pics=[];pose_records={}
    for name,cell in actions.items():
        if name not in morphs:
            pose_records[name]={"generated":False};continue
        setpose({name:1.})
        pic=render("action_"+name+".jpg",center=(0,-.02,.60),zoom=.86)
        pics.extend([(Image.open(N/(cell+".png")).convert("RGB"),name+" original"),(pic,name+" actual")])
        pose_records[name]={"generated":True,"render_saved":True,"native_alignment":action_records[name]}
    setpose({});montage(pics,"expression_viseme_review.jpg",cols=4)
    blinkpics=[]
    for name in ("blink_L","blink_R","blink","M"):
        if name not in morphs:continue
        setpose({name:1.});blinkpics.append((render(name+".jpg",center=(0,-.02,.60),zoom=.86),name))
    setpose({});montage(blinkpics,"blink_closure_review.jpg",cols=4)
    A["pose_review"]=pose_records
    A["combined_pose_audit"]=p391["pose_metrics"](skin,morphs,O,scene,render,montage,material,N,actions,D);save()
    setpose({})
    finalize_animation(scene,morphs,None,{})
    (O/"frames.json").write_text(json.dumps(A["animation"],indent=2))
    A["status"]="review_only";A["quality_pass"]=False;A["releaseApproved"]=False
    A["pending"]=["hair generation and sway","fun reference and three expression strengths","mouth/eye aperture and continuous collision gates","full face/hair render regression","audio sync and final publication"]
    stage("face_stage_review_complete")
    print("P415_FACE="+json.dumps({"parts":A["parts"],"actions":action_records,"patch_assy":A["patch_assy"],"pending":A["pending"]},allow_nan=False),flush=True)
    assert all(name in morphs for name in actions),"required observed action missing"
    assert A["patch_assy"]["passed"],"face patch seam or face assignment failed"
try:main()
except Exception as exc:
    A["errors"].append(str(exc));save();traceback.print_exc();raise
'''
# P416: P414 has native neutral images, not the legacy mandatory 4K files.
# Sample the real neck band using the registered silhouette. Do not upscale
# to fake independent evidence or replace absent samples with a generic color.
start='    # Neutral 4K source samples; derive a neck tone from observed skin'
end='    colors=np.array(tex_colors);angs=np.array(tex_angles)'
assert s.count(start)==1 and s.count(end)==1
a0=s.index(start);b0=s.index(end,a0)
s=s[:a0]+'''    # Derive neck tone from native registered skin in several cross sections.
    tex_colors=[];tex_angles=[];source_records={}
    for n,v in views.items():
        q=v["q"];pic=np.asarray(q["rgb"],float)/255.;hh,ww=pic.shape[:2]
        yy,xx=np.indices((hh,ww))
        nz=1-(yy-q["top"])/v["h"]
        center=np.interp(np.clip(1-nz,0,1),np.linspace(0,1,len(q["center"])),q["center"])
        rad=np.interp(np.clip(1-nz,0,1),np.linspace(0,1,len(q["radius"])),q["radius"])
        # Use the central cervical skin band, excluding the crop boundary,
        # jaw, background and isolated highlights; no synthetic resolution.
        interior=ndi.binary_erosion(q["mask"],iterations=1)
        neck_band=(nz>=low+.12*(top-low))&(nz<=low+.78*(top-low))
        inner=abs(xx-center)<=np.maximum(2,rad*.55)
        lum=pic.mean(axis=2)
        valid=neck_band&inner&interior&(pic[:,:,0]>pic[:,:,2]+.025)&(lum>.24)&(lum<.97)
        count=int(valid.sum())
        rec={"native_size":[ww,hh],"native_skin_pixels":count,"native_reference":True,"new_detail_inferred":False}
        if count>=12:
            vals=pic[valid];tone=np.median(vals,axis=0)
            rec["median_srgb"]=tone.tolist()
            tex_colors.append(tone);tex_angles.append(math.radians(v["a"]))
        source_records[n]=rec
    (O/"p416_neck_native_samples.json").write_text(json.dumps({"views":source_records,"accepted_views":len(tex_colors),"required_views":3,"native_resolution_not_resampled":True},indent=2))
    assert len(tex_colors)>=3,"neutral neck native texture evidence insufficient; inspect p416_neck_native_samples.json"
'''+s[b0:]
# Retain a recoverable checkpoint before neck UV baking and before speech checks.
old='    A["neck_surface"]=rebuild_neck_surface(skin,views,'
assert s.count(old)==1
s=s.replace(old,'    export("face_topology_before_neck_INCOMPLETE");stage("face_topology_checkpoint")\n'+old,1)
s=s.replace('stage("oral_brows_lashes")','stage("oral_brows_lashes");export("face_parts_before_motion_review_INCOMPLETE")',1)
p.write_text(s)
for p in (D/"p392_detect_actions.py",D/"p398_full_assembly.py"):py_compile.compile(str(p),doraise=True)
print("P415 face-only adapter compiled; source and checkpoint verified")
