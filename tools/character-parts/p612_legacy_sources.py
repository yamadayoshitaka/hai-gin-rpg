"""Recover exact archived P503 native source cells from old branch history.
Never certify P530 identity merely from filename. Produce audit even if missing."""
import base64,hashlib,io,json,subprocess,zipfile
from pathlib import Path
from PIL import Image
def main():
 root=Path("work/p612/character-sources");dest=root/"lucia/p612-legacy";dest.mkdir(parents=True,exist_ok=True)
 audit={"p530Verified":False,"status":"not-found","branch":"garan-face-batch-p529","candidates":[]}
 prefix="assets/face-jobs/lucia/three-sheet-v1/p503-native/"
 def git(*args):return subprocess.check_output(["git","-C","legacy",*args])
 try:
  history=git("log","-n","12","--format=%H","--",prefix).decode().splitlines()
  for commit in dict.fromkeys([git("rev-parse","HEAD").decode().strip(),*history]):
   paths=[p for p in git("ls-tree","-r","--name-only",commit,"--",prefix).decode().splitlines() if p.endswith(".b64")]
   if not paths:continue
   try:
    raw=base64.b64decode(b"".join(git("show",commit+":"+p).strip() for p in sorted(paths)),validate=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
     m=json.loads(z.read("candidate_manifest.json"));assert m["character"]=="lucia"
     views={};bald={}
     for kind,target in [("hair",views),("bald",bald)]:
      for v in ["front","left","right","back"]:
       slot=kind+"/"+({"left":"left_profile","right":"right_profile"}.get(v,v) if kind=="bald" else v)
       q=m["slots"][slot];b=z.read(q["path"]);assert hashlib.sha256(b).hexdigest()==q["sha256"]
       p=dest/(kind+"-"+v+".png");p.write_bytes(b)
       im=Image.open(io.BytesIO(b));assert list(im.size)==q["native_size"]
       target[v]={"url":str(p.relative_to(root)),"sha256":q["sha256"],"native_size":q["native_size"],"source_kind":"legacy-p503-"+kind,"source_slot":slot,"source_commit":commit}
     audit.update(status="legacy-p503-recovered",commit=commit,archiveSHA=hashlib.sha256(raw).hexdigest(),hair=views,bald=bald)
     break
   except Exception as e:audit["candidates"].append({"commit":commit,"error":str(e)[:300]})
 except Exception as e:audit["error"]=str(e)[:300]
 (dest/"audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
 print("P612_LEGACY",json.dumps(audit,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
