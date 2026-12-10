"""Common expression/viseme preview using registered source images.
All invisible articulation and image-feature estimates remain review-only."""
import os,json,math,hashlib,struct,shutil,wave
from pathlib import Path
import bpy,bmesh,numpy as np,cv2
from mathutils import Vector
from PIL import Image,ImageDraw
O=Path("work/p521");character=os.environ["CHARACTER"]
I=O/"face_input/native"
manifest=json.loads((I/"candidate_manifest.json").read_text())
assert manifest["character"]==character
cfg=json.loads((Path("assets/face-jobs")/character/"three-sheet-v1/hair-source-v2/assembly_registration.json").read_text())
assert cfg["identity_sha256"]==manifest["identity_sha256"]
bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(O/"P521_head_hair_motion.glb"))
def find(tag):
    tag=cfg.get("head_part_tags",{}).get(tag,tag).lower()
    # Exact suffix protects hair and unrelated face parts.
    q=[o for o in bpy.context.scene.objects if o.type=="MESH" and (o.name.lower().endswith("_"+tag) or o.name.lower()==tag)]
    assert len(q)==1,(tag,[o.name for o in q]);return q[0]
skin,nose,lips,lidL,lidR,eyeL,eyeR,oral=[find(t) for t in ("skin","nose","lips","lid_l","lid_r","eyeball_l","eyeball_r","oral_cavity")]
head=[skin,nose,lips,lidL,lidR,eyeL,eyeR,oral]
def coords(o):
    return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],np.float32)
def bounds(o):
    p=coords(o);return p.min(0),p.max(0)
def center(o):
    l,h=bounds(o);return (l+h)*.5
p0=coords(skin);lo,hi=p0.min(0),p0.max(0);H=float(hi[2]-lo[2])
assert .7<H<1.3
ml,mh=bounds(lips);mc=(ml+mh)*.5;mw=max(float((mh[0]-ml[0])*.5),.01);mz=float(mc[2]);my=float(mc[1])
eyes=[center(eyeL),center(eyeR)]
# Source pixel measurements: estimate mouth region with frontal face
# landmarks and red chroma, then detect dark aperture inside the lips.
# These are diagnostics, not certified source landmark annotations.
def measure(slot):
    r=manifest["slots"]["assy/"+slot];path=I/r["path"]
    assert hashlib.sha256(path.read_bytes()).hexdigest()==r["sha256"]
    im=Image.open(path).convert("RGBA");a=np.array(im);h,w=a.shape[:2]
    yy,xx=np.where(a[:,:,3]>127);assert len(xx)>100
    x0,x1,y0,y1=xx.min(),xx.max(),yy.min(),yy.max();bw=x1-x0;bh=y1-y0
    g=cv2.cvtColor(a[:,:,:3],cv2.COLOR_RGB2GRAY)
    detector=cv2.CascadeClassifier(cv2.data.haarcascades+"haarcascade_frontalface_default.xml")
    faces=detector.detectMultiScale(g,scaleFactor=1.10,minNeighbors=3,minSize=(max(20,w//8),max(20,h//8))) if not detector.empty() else []
    if len(faces):
        x,y,fw,fh=max(faces,key=lambda q:q[2]*q[3]);cx=x+fw*.5;ly=y+fh*.76;rx=fw*.30;ry=fh*.16;mode="face detector"
    else:
        cx=(x0+x1)*.5;ly=y0+bh*.69;rx=bw*.26;ry=bh*.13;fw=bw*.67;fh=bh*.64;mode="foreground estimate"
    xa=max(0,int(cx-rx));xb=min(w,int(cx+rx)+1);ya=max(0,int(ly-ry));yb=min(h,int(ly+ry)+1)
    roi=a[ya:yb,xa:xb,:3].astype(np.float32);lum=g[ya:yb,xa:xb].astype(np.float32)
    red=roi[:,:,0]-(roi[:,:,1]+roi[:,:,2])*.5
    threshold=max(8,float(np.percentile(red,75)))
    mask=(red>=threshold)&(a[ya:yb,xa:xb,3]>127)
    mask=cv2.morphologyEx(mask.astype(np.uint8),cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
    ys,xs=np.where(mask);ok=len(xs)>12
    if ok:
        xmin,xmax=np.percentile(xs,[4,96]);ymin,ymax=np.percentile(ys,[5,95])
    else:xmin,xmax,ymin,ymax=roi.shape[1]*.2,roi.shape[1]*.8,roi.shape[0]*.35,roi.shape[0]*.65
    box=[int(xa+xmin),int(ya+ymin),int(xa+xmax),int(ya+ymax)]
    sub=lum[max(0,int(ymin)):max(int(ymin)+1,int(ymax)+1),max(0,int(xmin)):max(int(xmin)+1,int(xmax)+1)]
    dark=(sub<min(105,float(np.median(lum))*.66))
    aperture=float(np.percentile(dark.sum(0),75)/max(fw,1)) if dark.size else 0.
    result={"slot":slot,"source":r["path"],"bbox":box,"mouth_width_face_ratio":float((xmax-xmin)/max(fw,1)),"mouth_height_face_ratio":float((ymax-ymin)/max(fw,1)),"dark_aperture_face_ratio":aperture,"feature_detected":bool(ok),"registration":mode,"source_sha256":r["sha256"]}
    out=im.convert("RGB");dd=ImageDraw.Draw(out);dd.rectangle(box,outline=(255,180,0),width=2);out.thumbnail((240,260));return result,out
mapping={"neutral":"front","joy":"joy","anger":"anger","sad":"sad","surprise":"surprise","blink":"blink","A":"viseme_A","I":"viseme_I","U":"viseme_U","E":"viseme_E","O":"viseme_O"}
metrics={};sheet=Image.new("RGB",(5*250,3*290),(28,33,39));dd=ImageDraw.Draw(sheet)
for j,(name,slot) in enumerate(mapping.items()):
    q,im=measure(slot);metrics[name]=q;x=j%5*250;y=j//5*290;dd.text((x+5,y+4),name+" | source measurement",fill="white");sheet.paste(im,(x+(250-im.width)//2,y+25))
sheet.save(O/"P521_expression_source_review.jpg",quality=94)
# Split only the lip patch at its central seam, so upper and lower
# lip can move apart. Keep the skin patch/approved neutral base fixed.
# This is a prototype cut on a plane; true curved oral anatomy is unverified.
bm=bmesh.new();bm.from_mesh(lips.data)
local=lips.matrix_world.inverted()@Vector(mc)
plane_no=(lips.matrix_world.to_3x3().transposed()@Vector((0,0,1))).normalized()
g=list(bm.verts)+list(bm.edges)+list(bm.faces)
res=bmesh.ops.bisect_plane(bm,geom=g,dist=.00003,plane_co=local,plane_no=plane_no,clear_inner=False,clear_outer=False)
cut=[e for e in res["geom_cut"] if isinstance(e,bmesh.types.BMEdge) and e.is_valid and len(e.link_faces)==2]
if cut:bmesh.ops.split_edges(bm,edges=cut)
bm.to_mesh(lips.data);bm.free();lips.data.update()
# Seam side from adjacent polygon centroid, not a discontinuous coordinate
# sign on duplicated seam vertices.
lp=coords(lips);sign=np.sign(lp[:,2]-mz);acc=np.zeros(len(lp));count=np.zeros(len(lp))
for poly in lips.data.polygons:
    ids=np.array(poly.vertices);acc[ids]+=np.mean(lp[ids,2])-mz;count[ids]+=1
seam=np.abs(lp[:,2]-mz)<.00015
sign[seam]=np.where(acc[seam]>=0,1,-1)
# Shared smooth displacement field across independently split face parts.
# Mouth amplitude is driven by measured image aperture/width differences
# with bounds; ambiguous image measurements use explicitly tagged priors.
neutral=metrics["neutral"];base_width=max(neutral["mouth_width_face_ratio"],.06)
specs={}
defaults={"A":(.055,.00),"I":(.018,.13),"U":(.022,-.19),"E":(.038,.10),"O":(.047,-.15),"joy":(.014,.13),"anger":(.006,-.04),"sad":(.006,-.02),"surprise":(.048,-.04)}
for name,(op,sp) in defaults.items():
    r=metrics[name]
    reliable=r["feature_detected"] and neutral["feature_detected"] and r["registration"]=="face detector"
    if reliable:
        aperture=max(0,r["dark_aperture_face_ratio"]-neutral["dark_aperture_face_ratio"])
        opening=float(np.clip(.45*op+.55*aperture,.005,.085))
        spread=float(np.clip(.45*sp+.55*(r["mouth_width_face_ratio"]/base_width-1),-.25,.25))
    else:opening,spread=op,sp
    specs[name]={"opening_H":opening,"spread":spread,"source_influenced":bool(reliable)}
names=list(specs)+["M","blink","fun"]
# All neutral values remain zero. A real closed mouth is the basis pose;
# M is a closing control and may be zero displacement on a sealed basis.
def add_shapes(o):
    p=coords(o);base=p.copy();inv=np.array(o.matrix_world.inverted().to_3x3(),dtype=np.float32)
    if o.data.shape_keys is None:o.shape_key_add(name="Basis")
    dx=(p[:,0]-mc[0])/mw;dz=(p[:,2]-mz)/max(.09*H,.001)
    local=np.exp(-dx**4/2-dz**2)*np.clip((my+.14*H-p[:,1])/(.10*H),0,1)
    # Taper to zero at actual lip corners; prevent open seams at endpoints.
    corner=np.clip(1-np.abs(dx),0,1)
    side0=sign if o==lips else np.sign(p[:,2]-mz)
    for name in names:
        q=np.zeros_like(p);mode="joy" if name=="fun" else name
        if mode in specs and o not in (eyeL,eyeR,lidL,lidR):
            a=specs[mode];opening=a["opening_H"]*H;spread=a["spread"]
            # Opening is split asymmetrically between upper and lower lip.
            q[:,2]+=np.where(side0>=0,.28,-.72)*opening*local*corner
            q[:,0]+=(p[:,0]-mc[0])*spread*local
            if mode in ("joy","sad","anger"):
                lift={"joy":.016,"sad":-.012,"anger":-.009}[mode]*H
                q[:,2]+=lift*np.exp(-((np.abs(dx)-.78)/.38)**2-dz**2)*local
            if mode in ("U","O"):q[:,1]-=.012*H*local
        if name in ("blink","joy","anger","sad","surprise","fun"):
            for ec in eyes:
                # Same eyelid displacement on skin and lid seam.
                d=(p-ec);w=np.exp(-(d[:,0]/(.095*H))**4-(d[:,2]/(.075*H))**2)*np.clip((ec[1]+.09*H-p[:,1])/(.07*H),0,1)
                if name=="blink":
                    if o in (eyeL,eyeR):q[:,2]-=d[:,2]*w*.88
                    else:q[:,2]-=d[:,2]*w*.96
                elif o not in (eyeL,eyeR):
                    strength={"joy":-.13,"fun":-.18,"anger":-.12,"sad":-.06,"surprise":.20}[name]
                    q[:,2]+=d[:,2]*w*strength
        if name=="M":q[:]=0
        key=o.shape_key_add(name=name,from_mix=False)
        key.data.foreach_set("co",(np.array([tuple(v.co) for v in o.data.vertices],np.float32)+q@inv.T).ravel())
        key.value=0
for ob in head:add_shapes(ob)
# Existing WAV and exact seconds from the audio clock. When a matching
# timed phoneme JSON is supplied use its vowel/mora timings. Otherwise
# only amplitude-based opening is claimed, not phoneme recognition.
voice_cfg=cfg.get("speech_review",{})
audio=Path(voice_cfg.get("audio","audio/voicevox/clips/b0a6b63deffd0ce9.wav"))
assert audio.is_file() and audio.suffix.lower()==".wav"
audio_sha=hashlib.sha256(audio.read_bytes()).hexdigest()
with wave.open(str(audio),"rb") as g:
    rate=g.getframerate();channels=g.getnchannels();width=g.getsampwidth();frames=g.getnframes();raw=g.readframes(frames)
assert width==2,"review requires PCM16 WAV"
samples=np.frombuffer(raw,dtype="<i2").astype(np.float32).reshape(-1,channels).mean(1)/32768.
duration=len(samples)/rate;fps=60
timings=[];timing_path=voice_cfg.get("phoneme_timing_json")
if timing_path:
    t=json.loads(Path(timing_path).read_text());assert t["audio_sha256"]==audio_sha
    for e in t["phonemes"]:
        assert 0<=e["start"]<e["end"]<=duration+.03
        timings.append(e)
energy=[]
for i in range(math.ceil(duration*fps)+1):
    t=i/fps;a=max(0,int((t-.012)*rate));b=min(len(samples),int((t+.012)*rate))
    energy.append(float(np.sqrt(np.mean(samples[a:b]**2))) if b>a else 0.)
peak=max(float(np.percentile(energy,90)),.005);out=[]
for i,r in enumerate(energy):
    t=min(i/fps,duration);level=float(np.clip((r/peak-.075)/.85,0,1));weights={k:0. for k in "AIUEOM"}
    if timings:
        for e in timings:
            if e["start"]<=t<e["end"]:
                v=e["phoneme"].upper()
                if v in "AIUEO" and len(v)==1:weights[v]=level
    else:weights["A"]=level
    weights["M"]=1-sum(weights[k] for k in "AIUEO")
    if i==0 or i==len(energy)-1:weights={k:float(k=="M") for k in "AIUEOM"}
    out.append({"t":t,"weights":weights})
shutil.copyfile(audio,O/"P521_speech_review.wav")
(O/"P521_speech_timeline.json").write_text(json.dumps({"audio":"P521_speech_review.wav","audio_sha256":audio_sha,"duration_seconds":duration,"fps":fps,"mode":"provided phoneme timing" if timings else "amplitude preview only","frames":out},indent=2))
# Save separate morph model; neutral bases are unchanged except lip seam
# topology. Do not claim teeth/tongue or dynamic collision certification.
bpy.context.scene.frame_set(1)
for ob in head:
    for k in ob.data.shape_keys.key_blocks:k.value=0
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=str(O/"P521_full_face_motion.glb"),export_format="GLB",use_selection=True,export_animations=True,export_skins=True,export_morph=True)
with (O/"P521_full_face_motion.glb").open("rb") as g:
    magic,ver,length=struct.unpack("<4sII",g.read(12));assert magic==b"glTF" and ver==2
    n,tag=struct.unpack("<I4s",g.read(8));j=json.loads(g.read(n))
morphs=sorted({x for m in j.get("meshes",[]) for x in m.get("extras",{}).get("targetNames",[])})
assert set(names)<=set(morphs),(names,morphs)
report={"character":character,"source_measurements":metrics,"specifications":specs,"exported_morphs":morphs,"lip_seam_cut_edges":len(cut),"mouth_closed_basis":True,"mouth_seal_verified":False,"phoneme_alignment_verified":False,"speech_mode":"timed phonemes" if timings else "amplitude only","duration":duration,"audio_sha256":audio_sha,"skins":len(j.get("skins",[])),"animation_clips":len(j.get("animations",[])),"review_only":True,"releaseApproved":False}
(O/"P521_expression_audit.json").write_text(json.dumps(report,indent=2))
print("P521_FACE_MOTION_COMPLETE",morphs,report["speech_mode"],flush=True)
