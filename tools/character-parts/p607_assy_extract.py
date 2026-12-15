"""P607: extract hair from registered assembly cells with bald reference.
Original sheets/cells and face inputs are never modified. No hair-only sheet required.
"""
import argparse,hashlib,json,io
from pathlib import Path
import numpy as np
import cv2
from PIL import Image
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(root,q):
 p=root/q["url"];assert digest(p)==q["sha256"],str(p)
 return np.array(Image.open(p).convert("RGB"))
# Coarse seeds calibrated against exact P606 assembly cells at 256x256.
SEEDS={
'lucia':{
'front':[(40,87),(47,46),(76,12),(112,0),(153,0),(188,18),(213,50),(226,102),(211,136),(211,176),(221,255),(184,255),(177,222),(180,177),(187,127),(165,111),(155,93),(133,130),(111,107),(96,86),(80,123),(75,174),(82,219),(83,255),(48,255),(54,216),(49,172),(46,125)],
'left':[(33,58),(49,37),(82,18),(110,0),(160,0),(195,13),(224,40),(252,78),(255,123),(238,120),(231,99),(215,92),(212,160),(216,216),(226,255),(192,255),(184,206),(188,141),(170,116),(152,125),(139,144),(137,168),(111,188),(99,208),(102,255),(38,255),(55,212),(49,186),(63,164),(73,131),(67,100),(47,96),(30,80)],
'back':[(35,92),(50,47),(77,14),(111,0),(161,0),(195,15),(218,48),(236,95),(231,134),(219,152),(224,190),(236,255),(199,255),(191,225),(173,255),(90,255),(72,224),(61,255),(27,255),(41,204),(46,151),(32,131)]},
'altea':{
'front':[(56,109),(65,80),(90,51),(122,43),(155,46),(185,61),(200,91),(210,125),(196,150),(190,179),(196,207),(186,220),(174,198),(175,154),(172,111),(151,87),(130,63),(111,84),(97,108),(86,146),(83,187),(90,215),(80,228),(68,194),(68,161),(55,142)],
'left':[(44,94),(50,66),(77,40),(104,28),(139,22),(170,30),(190,54),(210,77),(226,107),(235,140),(230,164),(213,185),(185,190),(169,177),(150,158),(137,153),(123,166),(111,180),(108,210),(99,232),(94,218),(96,173),(96,128),(83,115),(66,123),(50,116)],
'back':[(49,102),(64,69),(89,46),(126,41),(161,43),(189,58),(210,85),(222,116),(216,148),(200,171),(195,199),(175,218),(145,222),(111,220),(85,205),(70,185),(64,165),(49,140)]}}
for c in SEEDS:SEEDS[c]["right"]=[(256-x,y) for x,y in SEEDS[c]["left"]]
def extract(a,b,c,v):
 h,w=a.shape[:2];prior=np.zeros((h,w),np.uint8)
 cv2.fillPoly(prior,[np.rint(np.asarray(SEEDS[c][v])*[w/256,h/256]).astype(np.int32)],1)
 lab=cv2.cvtColor(a,cv2.COLOR_RGB2LAB).astype(float)
 L,A,B=lab.transpose(2,0,1)
 if c=="lucia":
  allowed=(L>58)&(B>=112)&(B<=130)&(A>=129)&(A<=144)
  strong=(L>105)&(B>=115)&(B<=126)&(A>=131)&(A<=141)
 else:
  allowed=(L>58)&(B>=135)&(B<=153)&(A>=129)&(A<=144)&((B-A)>-3)
  strong=(L>94)&(B>=138)&(B<=150)&(A>=130)&(A<=140)&((B-A)>1)
 k=max(3,int(round(min(h,w)/70))|1);ker=np.ones((k,k),np.uint8)
 near=cv2.dilate(prior,ker)>0;core=cv2.erode(prior,ker)>0
 m=np.uint8((near&allowed)|(core&strong));m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,ker);m&=np.uint8(near)
 n,l,stats,_=cv2.connectedComponentsWithStats(np.uint8((m==0)&core),8)
 for i in range(1,n):
  if stats[i,4]<h*w*.003:m[l==i]=1
 n,l,stats,_=cv2.connectedComponentsWithStats(m,8)
 if n>1:
  keep=stats[:,4]>=max(5,stats[1:,4].max()*.012);keep[0]=False;m=np.uint8(keep[l])
 yy,xx=np.where(m);assert len(xx)>h*w*.08 and yy.max()-yy.min()>h*.25,(c,v,len(xx))
 return m,float(m.mean()),[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)]
def main():
 p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args();root=a.root
 reg=json.loads((root/"manifest.json").read_text())
 for c,e in reg["characters"].items():
  if not e.get("model"):continue
  assert c in SEEDS, "uncalibrated character; source review required"
  d=root/c/"assy-hair-p607";d.mkdir(exist_ok=True);slots=e["face"]["slots"];views={}
  for v in ("front","left","right","back"):
   # Altea original labels have opposite profile convention to Lucia.
   source_view={"left":"right","right":"left"}.get(v,v) if c=="altea" else v
   aq=slots["assy/"+source_view];bq=slots["bald/"+({"left":"left_profile","right":"right_profile"}.get(source_view,source_view))]
   assy=read(root,aq);bald=read(root,bq)
   m,frac,box=extract(assy,bald,c,source_view)
   # Preserve exact source crop, mask separate. Registry points to original assy.
   mp=d/(v+"_mask.png");Image.fromarray(m*255).save(mp)
   rgb=np.median(assy[m>0],axis=0).astype(int).tolist()
   views[v]={**aq,"mask":str(mp.relative_to(root)),"mask_sha256":digest(mp),"mask_method":"P607 source-calibrated assembly chroma and spatial seeds","mask_review_required":True,"median_rgb":rgb,"bbox":box,"source_kind":"assy","source_slot":"assy/"+source_view,"bald_reference_sha256":bq["sha256"],"image_hair_fraction":frac}
   print("P607_ASSY",c,v,source_view,box,round(frac,3),flush=True)
  e["hair"]["views"]=views;e["hair"]["inputPolicy"]="assy_4views_calibrated_chroma"
 (root/"manifest-p607.json").write_text(json.dumps(reg,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
