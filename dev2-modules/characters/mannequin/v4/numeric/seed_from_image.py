"""Image-only frontal portrait adaptation; generic R13 topology is never rebuilt.
Classical image feature estimates, not an ML face-landmark detector. Fail closed on unusable images.
"""
import sys,json,hashlib
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, binary_closing, binary_fill_holes, label, distance_transform_edt
from scipy.optimize import least_squares
from audit_anatomy_glb_v4 import glb,read

def extract(photo,base,out):
 out=Path(out);out.mkdir(parents=True,exist_ok=True)
 im=Image.open(photo).convert('RGB');W,H=im.size
 ratio=600/max(W,H);a=np.asarray(im.resize((round(W*ratio),round(H*ratio)),Image.Resampling.LANCZOS)).astype(float)
 h,w=a.shape[:2];Y,X=np.mgrid[:h,:w];r,g,blue=a.transpose(2,0,1);lum=.299*r+.587*g+.114*blue
 # Chromatic skin plus frontal portrait prior; separate grey hair/background.
 skin=(r-g>5)&(r-blue>10)&(r>55)&(g>blue-2)&(r-g<75)
 skin=binary_closing(skin,iterations=3);lab,n=label(skin);counts=np.bincount(lab.ravel());counts[0]=0
 if counts.max()<.035*w*h:raise ValueError('No sufficiently large skin region')
 central=((abs(X-w*.5)<w*.3)&(Y>h*.12)&(Y<h*.88));counts=np.bincount(lab[central],minlength=n+1);counts[0]=0
 skin=binary_fill_holes(lab==counts.argmax());sy,sx=np.where(skin)
 left,right=np.percentile(sx,[4,96]);fw=right-left;cx=(left+right)/2
 # Eye-pair search: dark compact valleys in a broad upper facial band, with skin on both sides.
 resp=gaussian_filter(lum,max(2,fw*.012))-gaussian_filter(lum,max(5,fw*.055))
 # strongest small dark disk relative to surrounding pixels, with symmetric vertical plausibility
 eye_score=-resp + .18*(np.median(lum[skin])-gaussian_filter(lum,max(1,fw*.009)))
 def peak(reg,score):
  if not reg.any():raise ValueError('Empty feature search')
  y,x=np.unravel_index(np.argmax(np.where(reg,score,-1e9)),score.shape);return np.array([float(x),float(y)])
 # Search ranges expressed relative to detected face, not reference-image coordinates.
 ey=[]
 for sign in (-1,1):
  reg=(sign*(X-cx)>fw*.13)&(sign*(X-cx)<fw*.44)&(Y>h*.22)&(Y<h*.52)&(distance_transform_edt(~skin)<fw*.07)
  ey.append(peak(reg,eye_score))
 ey=np.array(ey);ipd=ey[1,0]-ey[0,0]
 if ipd<fw*.28 or ipd>fw*.87 or abs(ey[0,1]-ey[1,1])>ipd*.15:raise ValueError('Unreliable frontal eye pair: '+str(ey))
 ec=ey.mean(0);ex=[]
 # Light/shadow and dark contours near each iris; broad connected support, separate brow.
 dark=gaussian_filter(lum,1)-gaussian_filter(lum,max(4,ipd*.065))
 for c in ey:
  ox,oy=c;roi=(abs(X-ox)<.32*ipd)&(abs(Y-oy)<.12*ipd)
  q=roi&(dark<-max(6,np.percentile(-dark[roi],76)*.62))
  q=binary_closing(q,iterations=2);labs,num=label(q);near=(abs(X-ox)<.09*ipd)&(abs(Y-oy)<.08*ipd)
  ids=np.unique(labs[near]);ids=ids[ids!=0];q=np.isin(labs,ids);yy,xx=np.where(q)
  if len(xx)<10:raise ValueError('Eye contour unavailable')
  lo,hi=np.percentile(xx,[2,98]);top,bottom=np.percentile(yy,[4,96])
  ex.append({'center':c.tolist(),'left':float(lo),'right':float(hi),'top':float(top),'bottom':float(bottom),'contrast':float(np.mean(-dark[q]))})
 # Nose, lip seam: local extrema of normalized contrast; search below eye line with IPD priors.
 nx,ny=ec;nost=[]
 for sign in (-1,1):
  roi=(sign*(X-nx)>.035*ipd)&(sign*(X-nx)<.25*ipd)&(Y>ny+.50*ipd)&(Y<ny+.83*ipd)&skin
  nost.append(peak(roi,-dark))
 nost=np.array(nost);nose=nost.mean(0)
 # Lip chroma + crease response; find row and contiguous horizontal support around center.
 liproi=(abs(X-nx)<.40*ipd)&(Y>ny+.83*ipd)&(Y<ny+1.29*ipd)&skin
 lipscore=np.maximum(0,-dark)+np.maximum(0,(r-g)-gaussian_filter(r-g,max(5,ipd*.09)))*.85
 rows=(lipscore*liproi).sum(1)/np.maximum(liproi.sum(1),1)
 ly=float(np.argmax(gaussian_filter(rows,2)));roi=liproi&(abs(Y-ly)<.085*ipd)
 q=roi&(lipscore>max(5,np.percentile(lipscore[roi],68)));yy,xx=np.where(q)
 if len(xx)<10:raise ValueError('Lip crease unavailable')
 mouth=np.array([[np.percentile(xx,3),ly],[np.percentile(xx,97),ly]])
 jaw=[]
 for yy in (ny+.58*ipd,ny+1.22*ipd,ny+1.48*ipd):
  i=int(np.clip(yy,0,h-1));xs=np.flatnonzero(skin[i]&(abs(np.arange(w)-nx)<.85*ipd));jaw.append([float(xs.min()),float(xs.max()),float(i)] if len(xs)>10 else None)
 # Restrict projection to visible skin, excluding eyes/nose shadow/lip painted features only when mask unreliable.
 # Keep lip and nose included; z-buffer prevents transfer through geometry.
 face_mask=skin&(abs(X-nx)<.82*ipd)&(Y>ny-.20*ipd)&(Y<ny+1.58*ipd)
 for e in ex:
  c=e['center'];face_mask &= ~((abs(X-c[0])<.31*ipd)&(abs(Y-c[1])<.115*ipd))
 # Erode segmentation near hair and silhouette; UV stage also depth checks.
 mask=Image.fromarray((face_mask*255).astype('uint8')).resize((W,H),Image.Resampling.NEAREST);mask.save(out/'visible_skin.png')
 # Fit controls against actual morph displacement, using mesh anchor regions.
 d,b=glb(base);meshes={n['name']:d['meshes'][n['mesh']] for n in d['nodes'] if 'mesh' in n}
 m=meshes['ContinuousBody'];p=m['primitives'][0];v=read(d,b,p['attributes']['POSITION']).astype(float);names=m['extras']['targetNames'];defs=d['extras']['v4_numeric_schema']['controls']
 centers={s:read(d,b,meshes['Eyeball_'+s]['primitives'][0]['attributes']['POSITION']).mean(0) for s in 'RL'}
 c3=np.array([centers['R'],centers['L']]);sc=ipd/(c3[1,0]-c3[0,0]);origin=ec-np.array([c3[:,0].mean()*sc,-c3[:,1].mean()*sc])
 def proj(q):return q[..., [0,1]]*[sc,-sc]+origin
 px=proj(v);cache={}
 def delta(k,s):
  if (k,s) not in cache:cache[k,s]=read(d,b,p['targets'][names.index(defs[k]['targets'][int(s>0)])]['POSITION']).astype(float)
  return cache[k,s]
 # Individual anatomical anchor = weighted centroid of strong local morph support, on anterior surface.
 # It is a morph support proxy, not ground-truth anatomical correspondence.
 controls={};anchors=[]
 def anchor(key,goal,axis,side=None,weight=.75):
  if key not in defs or 'ContinuousBody' not in defs[key].get('nodes',[]):return
  q=delta(key,1);amp=np.abs(q[:,axis]);sel=(v[:,2]>c3[:,2].mean()-.045)
  if side:sel &= (v[:,0]*side>0)
  amp=np.where(sel,amp,0);mx=amp.max()
  if mx<1e-7:return
  ids=np.flatnonzero(amp>mx*.70);ww=amp[ids]**2;ww/=ww.sum()
  xy=ww@px[ids];anchors.append((key,axis,ids,ww,float(goal),float(weight),xy))
 for i,(s,e) in enumerate(zip('RL',ex)):
  sign=-1 if s=='R' else 1;outer=e['left'] if sign<0 else e['right'];inner=e['right'] if sign<0 else e['left']
  anchor('eye_inner_width_'+s,inner,0,sign,1.)
  anchor('eye_outer_width_'+s,outer,0,sign,1.)
  anchor('eye_upper_open_'+s,e['top'],1,sign,.75)
  anchor('eye_lower_open_'+s,e['bottom'],1,sign,.75)
 for k,span in [('face_cheek_width',jaw[0]),('face_jaw_width',jaw[1]),('face_chin_width',jaw[2])]:
  if span:anchor(k,span[1],0,1,.4);anchor(k,span[0],0,-1,.4)
 for s,pt in zip((-1,1),mouth):anchor('mouth_width',pt[0],0,s,.85)
 for s,pt in zip((-1,1),nost):anchor('nose_ala_width',pt[0],0,s,.55)
 keys=list(dict.fromkeys(x[0] for x in anchors))
 # Bounded coupled least squares in signed positive/negative morph directions.
 # Precompute anchor displacement once.
 matrix=np.zeros((len(anchors),len(keys),2));target=[];baseline=[];weights=[]
 for i,(k,axis,ids,ww,goal,weight,xy) in enumerate(anchors):
  target.append(goal);baseline.append(xy[axis]);weights.append(weight)
  for j,key in enumerate(keys):
   for t,s in enumerate((-1,1)):matrix[i,j,t]=(ww@delta(key,s)[ids,axis])*([sc,-sc][axis])
 target=np.array(target);baseline=np.array(baseline);weights=np.array(weights)
 def estimate(z):return baseline+matrix[:,:,0]@np.maximum(-z,0)+matrix[:,:,1]@np.maximum(z,0)
 def residual(z):return np.r_[(estimate(z)-target)*weights/ipd,z*.085]
 result=least_squares(residual,np.zeros(len(keys)),bounds=(-.85,.85),max_nfev=100)
 controls.update({k:round(float(x),5) for k,x in zip(keys,result.x)})
 # Visible image intensity informs hair brightness only; occluded hair shape, depth and body stay neutral.
 hair=(~skin)&(Y<ny)&(abs(X-nx)<.95*ipd)&(lum>65)&(abs(r-blue)<35)
 if hair.sum()>50:controls['hair_color_light']=float(np.clip(np.median(lum[hair])/125,.5,1.7))
 profile={'values':controls,'source':'automatic_image_features_morph_support_fit','reference_sha256':hashlib.sha256(Path(photo).read_bytes()).hexdigest()}
 cal={'image_size':[W,H],'eye_centers_px':(ey/ratio).tolist(),'source_mask_path':str((out/'visible_skin.png').resolve()),'feather_px':max(3,round(ipd*.05/ratio)),'blend':.65,'automatic_calibration':True,'report_directory':str(out.resolve())}
 report={'method':'classical frontal portrait feature estimates; morph-support proxy constrained fit','image_size':[W,H],'eye_centers_px':cal['eye_centers_px'],'eye_contours_preview':ex,'nostrils_px':(nost/ratio).tolist(),'mouth_corners_px':(mouth/ratio).tolist(),'visible_skin_pixels':int(np.count_nonzero(np.asarray(mask))),'fitted_controls':controls,'proxy_before_rms_px':float(np.sqrt(np.mean((baseline-target)**2))/ratio),'proxy_after_rms_px':float(np.sqrt(np.mean((estimate(result.x)-target)**2))/ratio),'optimization_converged':bool(result.success),'not_measured':['anatomical true landmark residual','occluded hair/back','body shape','depth','exact lash density'],'approved':False}
 for name,obj in [('profile',profile),('calibration',cal),('feature_report',report)]: (out/(name+'.json')).write_text(json.dumps(obj,indent=2,ensure_ascii=False))
 print(json.dumps(report,ensure_ascii=False),flush=True)
if __name__=='__main__':extract(*sys.argv[1:])
