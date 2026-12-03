"""P173 localized temple cleanup, protected upper hairline and existing beard.
New approved visual reference is an appearance target, not calibrated measurement."""
from p169_eye_root import *
from scipy.ndimage import map_coordinates,gaussian_filter,distance_transform_edt
h,hf,hc,hd=base['head_neck'];scale=4.;offset=np.array([500,1000]);H,W=1400,1100;maps={}
for sign in (-1,1):
 xy=np.c_[h[:,2],-h[:,1]]*1000*scale+offset;dep,tri,b=raster(xy,h[:,0]*1000*sign,hf.astype('i4'),H,W);valid=tri>=0;_,ii=distance_transform_edt(~valid,return_indices=True);maps[sign]=gaussian_filter(dep[tuple(ii)],1)
def warp(q):
 x,y,z=q.T*1000;xy=np.c_[q[:,2],-q[:,1]]*1000*scale+offset;sg=np.where(q[:,0]<0,-1,1);surf=np.zeros(len(q))
 for s in (-1,1):
  a=sg==s;surf[a]=map_coordinates(maps[s],[xy[a,1],xy[a,0]],order=1,mode='nearest')/1000
 boundary=np.interp(y,[35,60,85,105,125,145,160,180],[-2,4,8,13,23,47,75,95])-3
 w=np.clip((z-boundary)/10,0,1)*np.clip((abs(x)-38)/12,0,1)*np.clip((y-35)/15,0,1)*np.clip((115-y)/20,0,1)
 w=w*w*(3-2*w);delta=np.maximum(abs(q[:,0])-surf+.0012,0)*w;out=q.copy();out[:,0]-=sg*delta;return out.astype('f4')
def sideaudit(sc):
 result={}
 for a in (-90,90):
  _,_,ids=render(sc,a,W=600,H=600,scale=2,off=np.array([300,500]));ns=list(sc);yy,xx=np.indices(ids.shape);z=(xx-300)/2*(-np.sign(a));y=(500-yy)/2;roi=(y>=65)&(y<=125)&(z>=18)&(z<=60);hair=np.isin(ids,[i for i,k in enumerate(ns) if k.startswith('hair_')]);burn=np.isin(ids,[i for i,k in enumerate(ns) if 'sideburn' in k]);burnroi=(y>=48)&(y<=95)&(z>=-10)&(z<=45);result[str(a)]={'cheekHair':int((hair&roi).sum()),'sideburnPixels':int((burn&burnroi).sum())}
 return result
sc=dict(base)
for k in ('hair_fused','hair_swept_fibers'):
 q,f,c,d=sc[k];sc[k]=(warp(q),f,c,d)
cl=closed(base);assert all(x==0 for x in cl.values()) and min(eyes(sc))>=.95 and closed(sc)==cl
bm,_=evaluate(base);m,_=evaluate(sc);bs=sideaudit(base);sa=sideaudit(sc)
assert all(m[k]['holes']<=bm[k]['holes'] for k in bm)
assert sum(x['cheekHair'] for x in sa.values())<sum(x['cheekHair'] for x in bs.values())
# Intentional change to a new grooming target; disclose historical mask mismatch.
assert min(m[k]['hair']-bm[k]['hair'] for k in bm)>=-.06
out=Path(sys.argv[2]).resolve();export(sc,out)
actual=load(out);assert closed(actual)==cl and min(eyes(actual))>=.95
report={'baselineSide':bs,'finalSide':sa,'oldReferenceMetrics':bm,'newReferenceMetrics':m,'eyes':eyes(actual),'closure':cl,'releaseApproved':False,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
out.with_suffix('.audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
