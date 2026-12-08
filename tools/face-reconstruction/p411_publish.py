"""Stage only a fully verified optimized release; never change other registry entries."""
import hashlib,json,re,shutil,sys
from pathlib import Path
from p411_release_gate import read_glb,check_quality,require
model,review,registry=map(Path,sys.argv[1:4]);cid=sys.argv[4]
require(re.fullmatch(r"[a-z0-9_-]+",cid),"bad character")
a=json.loads((review/"audit.json").read_text());check_quality(a)
v=json.loads((review/"release_validation.json").read_text())
f=json.loads((review/"frames.json").read_text())
sha=hashlib.sha256(model.read_bytes()).hexdigest()
require(v.get("optimized_sha256")==sha,"optimized hash not verified")
require(v.get("character")==cid,"wrong character")
for k in ("source_verified","blender_reimport_verified","frame_motion_verified","all_actions_and_combinations_verified","contact_clear","visual_quality_verified","browser_playback_verified","optimization_equivalence_verified","actual_audio_sync_verified"):
    require(v.get(k) is True,"missing verified gate: "+k)
require(f.get("fps")==30,"frame rate")
d,_=read_glb(model)
names={x.get("name") for x in d.get("animations",[])}
expected={"joy","joy_mid","joy_strong","anger","anger_mid","anger_strong","sad","sad_mid","sad_strong","fun","fun_mid","fun_strong","surprise","confusion","shy","resolve","blink","A","I","U","E","O"}
require(expected<=set(f["clips"])<=names,"missing framed action")
require(20<model.stat().st_size<100000000,"GLB size invalid")
version=v["version"];require(re.fullmatch(r"P[0-9]+",version),"bad version")
p=registry/"face-registry/manifest.json";m=json.loads(p.read_text());require(m.get("schema")==1,"wrong registry schema")
old=m["characters"].get(cid,{})
if old:
    require(int(version[1:])>=int(old["version"][1:]),"version downgrade")
    require(version!=old["version"] or old["sha256"]==sha,"same version with different bytes")
target="face-registry/models/"+cid+"/review.glb"
m["characters"][cid]={"version":version,"filename":cid+"_"+version+"_REVIEW.glb","path":target,"sha256":sha,"bytes":model.stat().st_size,"meshes":len(d["meshes"]),"animations":len(d.get("animations",[])),"releaseApproved":False,"actionFrames":f}
dest=registry/target;dest.parent.mkdir(parents=True,exist_ok=True)
shutil.copyfile(model,dest);p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+"\n")
