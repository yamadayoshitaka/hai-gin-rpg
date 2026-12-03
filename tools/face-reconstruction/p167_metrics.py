from pathlib import Path
import sys,json,struct,hashlib,copy
import numpy as np
from scipy.ndimage import binary_fill_holes,distance_transform_edt
from PIL import Image,ImageDraw
from render_actual import load,render,raster
R=Path(__file__).parent;src=Path(sys.argv[1]).resolve();base=load(src)
views=[('front',0,[220,327],1.5,'garan/front.png','garan/hair_front_mask.png'),('side',-90,[238,331],1.5,'garan/side.png','garan/hair_side_mask.png'),('back',180,[216,327],1.5,'garan/back.png','garan/hair_back_mask.png'),('obliqueL',35,[131,318],1.38,'obliqueL.png','obliqueL_mask.png'),('obliqueR',-35,[131,318],1.38,'obliqueR.png','obliqueR_mask.png')]
polys={'front':[(143,91),(162,80),(189,80),(216,77),(245,79),(268,87),(281,113),(292,145),(306,185),(303,211),(297,241),(284,274),(265,310),(240,338),(218,347),(195,343),(175,330),(150,305),(132,272),(121,239),(117,207),(121,172),(129,128)],'side':[(304,106),(329,98),(346,106),(353,133),(362,148),(366,158),(373,177),(389,202),(394,220),(385,232),(370,238),(377,249),(375,262),(381,278),(376,302),(365,329),(346,345),(317,339),(289,322),(264,302),(250,278),(240,246),(238,216),(251,180),(267,157),(279,132)],'obliqueL':[(26,105),(48,92),(79,95),(108,100),(133,113),(156,125),(175,146),(190,166),(195,185),(184,216),(176,243),(164,270),(151,298),(133,320),(106,329),(78,327),(54,309),(36,285),(28,258),(20,236),(17,210),(17,179),(24,155),(23,131)],'obliqueR':[(92,102),(118,98),(144,97),(175,96),(199,103),(221,117),(239,140),(250,164),(252,188),(247,210),(251,225),(246,240),(246,260),(239,285),(227,311),(210,325),(186,327),(157,317),(133,301),(111,277),(95,252),(85,224),(82,193),(83,159),(86,130)]}
def poly(shape,pts):
 im=Image.new('1',(shape[1],shape[0]));ImageDraw.Draw(im).polygon(pts,fill=1);return np.asarray(im)
parts={'front':{'eye': [[(154,169),(165,160),(179,160),(190,162),(198,169),(190,177),(176,179),(164,175)],[(244,169),(252,162),(265,160),(280,161),(289,168),(280,176),(265,179),(252,176)]], 'lip':[[(188,273),(196,269),(204,266),(213,264),(220,265),(228,264),(238,266),(250,269),(260,273),(250,276),(238,279),(228,280),(220,281),(213,280),(204,278),(196,276)]]},'side':{'ear':[[(179,169),(190,161),(206,163),(220,173),(226,186),(225,206),(219,222),(211,235),(199,233),(185,224),(175,208),(171,188)]]},'obliqueL':{'ear':[[(207,169),(220,158),(238,158),(246,166),(249,183),(243,204),(232,221),(218,224),(209,214),(205,194)]]},'obliqueR':{'ear':[[(42,173),(50,161),(64,159),(73,171),(74,193),(67,212),(55,224),(44,220),(39,201)]]}}
viewdata=[]
for n,a,o,s,ip,mp in views:
 ref=Image.open(R/ip).convert('RGB');hm=np.asarray(Image.open(R/mp))>0;sh=hm.shape;fm=poly(sh,polys[n])&~hm if n in polys else None
 pm={k:np.logical_or.reduce([poly(sh,p) for p in ps]) for k,ps in parts.get(n,{}).items()}
 if n=='side':pm['nose']=poly(sh,[(350,176),(371,176),(376,190),(386,204),(393,218),(393,225),(385,232),(371,237),(350,237)]);pm['nose_roi']=poly(sh,[(350,176),(431,176),(431,237),(350,237)])
 viewdata.append((n,a,np.array(o),s,ref,hm,fm,pm))
def proj(v,a,o,s):
 t=np.deg2rad(a);return v*1000@np.array([[np.cos(t)*s,0,-np.sin(t)*s],[0,-s,0]]).T+o,v*1000@np.array([np.sin(t),0,np.cos(t)])
def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
def evaluate(sc):
 ns=list(sc);m={};pics=[]
 for n,a,o,s,ref,hm,fm,pm in viewdata:
  im,_,ids=render(sc,a,W=hm.shape[1],H=hm.shape[0],scale=s,off=o);hair=np.isin(ids,[i for i,k in enumerate(ns) if k.startswith('hair_')]);h=ids==ns.index('head_neck');v,f=sc['head_neck'][:2];xy,z=proj(v,a,o,s);_,fi,b=raster(xy,z,f.astype('i4'),*hm.shape);ok=h&(fi>=0);p=np.zeros((*hm.shape,3),np.float32);tr=f[fi[ok]];w=np.c_[1-b[ok].sum(1),b[ok]];p[ok]=(v[tr]*w[:,:,None]).sum(1)
  face=(ok&(p[:,:,1]>-.020)&(p[:,:,2]>-.016)&((p[:,:,1]>.016)|(p[:,:,2]>.035)))|np.isin(ids,[i for i,k in enumerate(ns) if k.startswith(('eye_','lid_','beard_fibers_','sideburn_','lip_','teeth_')) or k in ('moustache','chin_beard','tongue','oral_cavity')]);m[n]={'hair':iou(hair,hm),'holes':int((binary_fill_holes(hair)&~hair&h&(distance_transform_edt(hm)>2)).sum())}
  if fm is not None:m[n]['face']=iou(face,fm)
  for k,target in pm.items():
   if k=='nose_roi':continue
   pred=face&pm['nose_roi'] if k=='nose' else np.isin(ids,[i for i,x in enumerate(ns) if x.startswith(k+'_')]);m[n][k]=iou(pred,target)
  pics.append((n,ref,im))
 return m,pics
def closure(sc):
 ret={}
 for a in [0,35,-35]:
  for state in ['blink','M','']:
   _,ct,_=render(sc,a,state,W=432,H=432,scale=1.5,off=np.array([220,327]));ret[f'{a}_{state or "N"}']=sum(v for k,v in ct.items() if k.startswith('eye_')) if state=='blink' else sum(v for k,v in ct.items() if k.startswith('teeth_') or k=='tongue')
 return ret
