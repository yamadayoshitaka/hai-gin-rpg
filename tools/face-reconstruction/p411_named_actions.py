"""Create persistent named facial NLA clips from actual Blender morphs.
Run on a new copy of a completed BLEND, not on original references.
Missing or zero-displacement shapes fail rather than create dummy actions.
"""
import bpy, json, os, math
from pathlib import Path
src=Path(os.environ["FACE_RELEASE_BLEND"]).resolve()
out=Path(os.environ["FACE_RELEASE_OUT"]).resolve();out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(src))
scene=bpy.context.scene;scene.render.fps=30;scene.render.fps_base=1
meshes=[o for o in scene.objects if o.type=="MESH" and o.name.startswith("Character_")]
rigs=[o for o in scene.objects if o.type=="ARMATURE" and "hair_root" in o.data.bones]
assert meshes and rigs,"missing exportable character or hair rig"
owners=list({o.data.shape_keys for o in meshes if o.data.shape_keys})
assert owners,"missing facial morph data"
def canon(s):return "".join(c for c in s.lower() if c.isalnum())
def nonzero(k,b):
    return any((v.co-w.co).length_squared>1e-12 for v,w in zip(k.data,b.data))
def find(keys,aliases):
    return next((k for k in list(keys.key_blocks)[1:] if canon(k.name) in aliases and nonzero(k,keys.key_blocks[0])),None)
spec={}
for name,aliases in {"joy":["joy","happy","smile"],"anger":["anger","angry"],"sad":["sad","sadness"],"fun":["fun","laugh","laughing"]}.items():
    for suffix,strength in [("",.35),("_mid",.65),("_strong",1.)]:
        spec[name+suffix]=([canon(name+suffix)] if suffix else [],list(map(canon,aliases)),strength)
for name in ["surprise","confusion","shy","resolve","blink","A","I","U","E","O"]:
    aliases=[name]
    if name=="blink":aliases+=["eyeBlink","closed_eye","eyes_closed"]
    if name in "AIUEO" and len(name)==1:aliases+=["viseme_"+name,"mouth_"+name]
    spec[name]=([],list(map(canon,aliases)),1.)
frames={}
for owner in owners:
    ad=owner.animation_data_create()
    if ad.action:ad.action.use_fake_user=True;ad.action=None
    for track in ad.nla_tracks:
        for strip in track.strips:
            if strip.action:strip.action.use_fake_user=True
    # Retain old actions as datablocks, avoid mixing legacy tracks with named clips.
    for track in list(ad.nla_tracks):ad.nla_tracks.remove(track)
    for k in list(owner.key_blocks)[1:]:k.value=0
for name,(preferred,aliases,strength) in spec.items():
    made=0
    for owner in owners:
        k=find(owner,preferred) if preferred else None
        value=1. if k else strength
        k=k or find(owner,aliases)
        if k is None:continue
        ad=owner.animation_data
        for f,val in [(1,0.),(7,value),(13,value),(19,0.)]:
            k.value=val;k.keyframe_insert(data_path="value",frame=f)
        action=ad.action;assert action is not None
        action.name="P411_"+name+"_"+owner.name;action.use_fake_user=True
        ad.action=None
        track=ad.nla_tracks.new();track.name=name
        track.strips.new(name,1,action)
        k.value=0;made+=1
    assert made,"missing or static morph: "+name
    frames[name]={"fps":30,"start":1,"peak_start":7,"peak_end":13,"end":19,"owners":made}
# Keep the actual pre-existing hair animation, if any.
for rig in rigs:
    ad=rig.animation_data
    if ad and ad.action:
        a=ad.action;a.use_fake_user=True;ad.action=None
        tr=ad.nla_tracks.new();tr.name="hair_sway_original"
        tr.strips.new(a.name,int(a.frame_range[0]),a)
scene.frame_start=1;scene.frame_end=max(19,scene.frame_end)
scene.frame_set(1)
bpy.ops.object.select_all(action="DESELECT")
for o in meshes+rigs:o.select_set(True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(out/"framed.blend"),compress=True)
props=bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
kw=dict(filepath=str(out/"framed.glb"),export_format="GLB",use_selection=True,export_morph=True,export_animations=True)
if "export_animation_mode" in props:kw["export_animation_mode"]="NLA_TRACKS"
else:raise RuntimeError("Blender exporter lacks explicit NLA track export")
bpy.ops.export_scene.gltf(**kw)
(out/"frames.json").write_text(json.dumps({"fps":30,"clips":frames,"source_blend":str(src),"neutral_is_rest_pose":True},indent=2))
