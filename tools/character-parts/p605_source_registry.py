"""P605 exact adopted source sheets and cells, no generated or substituted images."""
import argparse,hashlib,json,zipfile,io
from pathlib import Path
import numpy as np
from PIL import Image
import sys
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument("--source",type=Path,required=True);p.add_argument("--out",type=Path,required=True);a=p.parse_args()
 src=a.source.resolve();out=a.out.resolve();out.mkdir(parents=True,exist_ok=True)
 sys.path.insert(0,str(src/"tools/face-reconstruction"))
 from p499_alpha_superres import alpha_candidate
 registry={"schema":"character-source-registry-v1","revision":"P605","characters":{}}
 for c,label in [("lucia","リュシア"),("altea","アルテア"),("garan","ガラン")]:
  m=json.loads((src/f"assets/face-jobs/current-reference-p545/{c}/source_manifest.json").read_text());assert m["character"]==c
  slots=m["slots"];dest=out/c;dest.mkdir(exist_ok=True);sheets={};cells={};hair={};cache={}
  for key,r in slots.items():
   stage=key.split("/")[0];assert stage in ("assy","bald","hair")
   arc=src/r["source_archive"];assert arc.resolve().is_relative_to(src)
   if arc not in cache:
    assert sha(arc.read_bytes())==r["archive_sha256"];cache[arc]=zipfile.ZipFile(arc)
   assert r["source_member"].split("/")[:2]==["review",c]
   data=cache[arc].read(r["source_member"]);assert sha(data)==r["member_sha256"]
   if stage not in sheets:
    name=stage+".webp";(dest/name).write_bytes(data)
    sheets[stage]={"url":c+"/"+name,"sha256":sha(data),"native_size":list(Image.open(io.BytesIO(data)).size)}
   else:assert sheets[stage]["sha256"]==sha(data)
   im=Image.open(io.BytesIO(data)).convert("RGB").crop(tuple(r["crop_box"]));buf=io.BytesIO();im.save(buf,format="PNG");raw=buf.getvalue();assert sha(raw)==r["sha256"],key
   rel=key+".png";f=dest/rel;f.parent.mkdir(exist_ok=True);f.write_bytes(raw)
   record={"url":c+"/"+rel,"sha256":sha(raw),"native_size":r["native_size"],"source_member":r["source_member"],"crop_box":r["crop_box"]}
   cells[key]=record
   if key in ("hair/front","hair/left","hair/right","hair/back"):
    rgb=np.asarray(im);alpha,method=alpha_candidate(rgb,"silhouette");mask=(alpha>=128)
    if .015<mask.mean()<.96:
     mp=dest/(key+"_mask.png");Image.fromarray(np.uint8(mask)*255).save(mp)
     yy,xx=np.where(mask);color=np.median(rgb[mask],axis=0).astype(int).tolist()
     record={**record,"mask":c+"/"+key+"_mask.png","mask_method":method,"mask_review_required":True,"median_rgb":color,"bbox":[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)]}
    hair[key.split("/")[1]]=record
  for z in cache.values():z.close()
  assert set(hair)=={"front","left","right","back"} and set(sheets)=={"assy","bald","hair"}
  face={"character":c,"input_policy":"assy_and_bald_only","sheets":{k:sheets[k] for k in ("assy","bald")},"slots":{k:r for k,r in cells.items() if k.startswith(("assy/","bald/"))}}
  (dest/"face-input.json").write_text(json.dumps(face,ensure_ascii=False,indent=2))
  registry["characters"][c]={"displayName":label,"face":{"assy":sheets["assy"],"skinhead":sheets["bald"],"input":c+"/face-input.json","slots":face["slots"]},"hair":{"views":hair,"sheet":sheets["hair"]},"model":None,"sourceVerified":True}
 (out/"manifest.json").write_text(json.dumps(registry,ensure_ascii=False,indent=2))
 print("P605_REGISTERED",[(k,len(v["face"]["slots"]),list(v["hair"]["views"])) for k,v in registry["characters"].items()])
if __name__=="__main__":main()
