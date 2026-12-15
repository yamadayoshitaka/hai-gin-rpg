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
def foreground(rgb):
 h,w=rgb.shape[:2];lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype(np.float32)
 margin=max(2,min(h,w)//24);edge=np.concatenate((lab[:margin].reshape(-1,3),lab[-margin:].reshape(-1,3),lab[:,:margin].reshape(-1,3),lab[:,-margin:].reshape(-1,3)))
 # Cluster common border colors rather than assuming white/green.
 cv2.setRNGSeed(607);_,labels,centers=cv2.kmeans(edge,4,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,.1),1,cv2.KMEANS_PP_CENTERS)
 dist=np.min(np.linalg.norm(lab[:,:,None,:]-centers[None,None,:,:],axis=-1),axis=2)
 mask=np.uint8(dist>15)
 n,l,stats,_=cv2.connectedComponentsWithStats(mask,8)
 if n>1:
  largest=1+np.argmax(stats[1:,4]);mask=np.uint8(l==largest)
 return mask,lab
def bounds(m):
 y,x=np.where(m);assert len(x)>20,"foreground too small"
 return [int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)]
def extract(a,b,view):
 fg,lab=foreground(a);bf,bl=foreground(b)
 h,w=fg.shape;ax,ay,ar,ab=bounds(fg);bx,by,br,bb=bounds(bf)
 # Learn skin palette from the bald reference, excluding eyes, edge
 # antialiasing, background and the lower neck boundary.
 er=cv2.erode(bf,np.ones((5,5),np.uint8));yy,xx=np.indices(bf.shape)
 region=er.astype(bool)&(yy>by+(bb-by)*.25)&(yy<by+(bb-by)*.75)&(xx>bx+(br-bx)*.20)&(xx<bx+(br-bx)*.80)
 skin=bl[region]
 if len(skin)<20:skin=bl[er>0]
 assert len(skin)>10,"no bald skin samples"
 cv2.setRNGSeed(607);_,_,centers=cv2.kmeans(skin.astype(np.float32),5,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,30,.1),1,cv2.KMEANS_PP_CENTERS)
 skinDist=np.min(np.linalg.norm(lab[:,:,None,:]-centers[None,None,:,:],axis=-1),axis=2)
 y,x=np.indices((h,w));rel=(y-ay)/max(1,ab-ay);mid=(ax+ar)*.5
 # A full-head assembly contains both face and hair. Use bald skin
 # evidence plus spatial seeds; do not treat the full face as hair.
 possible=(fg>0)&((skinDist>15)|(rel<.30))
 central=(abs(x-mid)<(ar-ax)*.21)&(rel>.39)
 if view!="back":possible&=~(central&(skinDist<24))
 possible&=~((rel>.82)&(skinDist<23))
 if view=="back":possible&=~((rel>.72)&(skinDist<15))
 seeds=np.full((h,w),cv2.GC_BGD,np.uint8);seeds[fg>0]=cv2.GC_PR_BGD
 seeds[possible]=cv2.GC_PR_FGD
 sure=(fg>0)&(rel<.21)&(skinDist>10)
 if sure.sum()<12:sure=(fg>0)&(rel<.16)
 seeds[sure]=cv2.GC_FGD
 seeds[(fg>0)&(skinDist<8)&(rel>.38)]=cv2.GC_BGD
 try:
  cv2.grabCut(a,seeds,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),3,cv2.GC_INIT_WITH_MASK)
  m=np.uint8((seeds==cv2.GC_FGD)|(seeds==cv2.GC_PR_FGD))
 except cv2.error:m=np.uint8(possible)
 m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8));m&=fg
 n,l,stats,_=cv2.connectedComponentsWithStats(m,8)
 if n>1:
  big=stats[1:,4].max();keep=stats[:,4]>=max(8,big*.035);keep[0]=False;m=np.uint8(keep[l])
 frac=float(m.sum()/max(1,fg.sum()))
 if not .09<frac<.98:
  # Conservative alternative from the same assembly, never another character.
  m=np.uint8(possible);frac=float(m.sum()/max(1,fg.sum()))
 assert .06<frac<.995,(view,"ambiguous hair extraction",frac)
 return m,frac,bounds(m)
def main():
 p=argparse.ArgumentParser();p.add_argument("root",type=Path);a=p.parse_args();root=a.root
 reg=json.loads((root/"manifest.json").read_text())
 for c,e in reg["characters"].items():
  if not e.get("model"):continue
  d=root/c/"assy-hair-p607";d.mkdir(exist_ok=True);slots=e["face"]["slots"];views={}
  for v in ("front","left","right","back"):
   aq=slots["assy/"+v];bq=slots["bald/"+({"left":"left_profile","right":"right_profile"}.get(v,v))]
   assy=read(root,aq);bald=read(root,bq)
   m,frac,box=extract(assy,bald,v)
   # Preserve exact source crop, mask separate. Registry points to original assy.
   mp=d/(v+"_mask.png");Image.fromarray(m*255).save(mp)
   rgb=np.median(assy[m>0],axis=0).astype(int).tolist()
   views[v]={**aq,"mask":str(mp.relative_to(root)),"mask_sha256":digest(mp),"mask_method":"P607 assy crop + bald skin palette / GrabCut","mask_review_required":True,"median_rgb":rgb,"bbox":box,"source_kind":"assy","bald_reference_sha256":bq["sha256"],"foreground_hair_fraction":frac}
   print("P607_ASSY",c,v,box,round(frac,3),flush=True)
  e["hair"]["views"]=views;e["hair"]["inputPolicy"]="assy_4views_with_bald_skin_exclusion"
 (root/"manifest-p607.json").write_text(json.dumps(reg,ensure_ascii=False,indent=2))
if __name__=="__main__":main()
