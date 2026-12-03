"""P166: visible multiview residuals applied to actual GLB vertex colors."""
from pathlib import Path
import sys,struct,json,hashlib
import numpy as np
from PIL import Image
from scipy.ndimage import binary_erosion
from scipy.sparse import coo_matrix
work=Path(sys.argv[1]).resolve(); src=Path(sys.argv[2]).resolve(); dst=Path(sys.argv[3]).resolve()
sys.path.insert(0,str(work))
from render_actual import load,raster,render
scene=load(src); names=list(scene); hair=[n for n in names if n.startswith('hair_')]
raw=src.read_bytes(); n=struct.unpack_from('<I',raw,12)[0]; g=json.loads(raw[20:20+n]); b=bytearray(raw[28+n:]); meshes={m['name']:m['primitives'][0] for m in g['meshes']}
views=[(k,a,o,1.5,work/'garan'/('hair_'+k+'_mask.png'),work/'garan'/(k+'.png')) for k,a,o in [('front',0,[220,327]),('side',-90,[238,331]),('back',180,[216,327])]]
for rec in json.loads((work/'new_reference_profile.json').read_text())['views']:
 if rec['name'].startswith('oblique'):views.append((rec['name'],rec['angle'],rec['offset'],rec['scales'][0],work/rec['mask'],work/(rec['name']+'.png')))
offsets={}; total=0; old=[]
for name in hair:
 v,f,c,d=scene[name]; offsets[name]=total; total+=len(v);old.append(c)
old=np.concatenate(old).astype(np.float64)
rows=[];cols=[];weights=[];targets=[];viewweights=[];count=0; diagnostics={}
for key,ang,off,scale,mp,rp in views:
 mask=np.asarray(Image.open(mp).convert('L'))>127; im=np.asarray(Image.open(rp).convert('RGB'),float)/255;H,W=mask.shape
 a=np.deg2rad(ang); P=np.array([[np.cos(a)*scale,0,-np.sin(a)*scale],[0,-scale,0]]); C=np.array([np.sin(a),0,np.cos(a)])
 depth=np.full((H,W),-1e6); ids=np.full((H,W),-1,np.int16); tri=np.full((H,W),-1,np.int32); bary=np.zeros((H,W,2),np.float32)
 for i,(name,(v,f,c,d)) in enumerate(scene.items()):
  dd,tt,bb=raster(v*1000@P.T+off,v*1000@C,f.astype('i4'),H,W); ok=(tt>=0)&(dd>depth);depth[ok]=dd[ok];ids[ok]=i;tri[ok]=tt[ok];bary[ok]=bb[ok]
 valid=binary_erosion(mask,iterations=1)&np.isin(ids,[names.index(x) for x in hair]);nv=int(valid.sum()); diagnostics[key]={'visibleSourcePixels':nv}
 for name in hair:
  ok=valid&(ids==names.index(name)); size=int(ok.sum())
  if not size:continue
  f=scene[name][1]; indices=f[tri[ok]]+offsets[name]; bb=bary[ok]; ww=np.c_[1-bb.sum(1),bb]; rgb=im[ok]; linear=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
  rows.append(np.repeat(np.arange(count,count+size),3));cols.append(indices.ravel());weights.append(ww.ravel());targets.append(linear);viewweights.append(np.full(size,(3 if key=='front' else 1)/max(nv,1)));count+=size
A=coo_matrix((np.concatenate(weights),(np.concatenate(rows),np.concatenate(cols))),shape=(count,total)).tocsr(); target=np.concatenate(targets); vw=np.concatenate(viewweights);vw/=vw.mean(); denom=np.maximum(A.T@vw,1e-6); active=denom>1e-5
def srgb(x):return np.where(x<=.0031308,12.92*x,1.055*np.maximum(x,0)**(1/2.4)-.055)
ref=srgb(target); c=old.copy(); base_err=float(np.average(np.abs(srgb(A@c)-ref).mean(1),weights=vw));best=(base_err,c.copy()); history=[base_err]
for step in range(12):
 pred=A@c; residual=target-pred; robust=1/np.maximum(np.abs(srgb(pred)-ref).mean(1),.035); w=vw*robust; d=np.maximum(A.T@w,1e-6);delta=(A.T@(residual*w[:,None]))/d[:,None];delta[~active]=0
 candidate=np.clip(c+.65*delta,np.maximum(0,old-.16),np.minimum(1,old+.16)); score=float(np.average(np.abs(srgb(A@candidate)-ref).mean(1),weights=vw));history.append(score)
 if score<best[0]:best=(score,candidate.copy())
 c=candidate
c=best[1]
def add_color(arr):
 arr=np.ascontiguousarray(arr,dtype='<f4');b.extend(b'\0'*(-len(b)%4)); off=len(b);b.extend(arr.tobytes());g['bufferViews'].append({'buffer':0,'byteOffset':off,'byteLength':arr.nbytes,'target':34962});g['accessors'].append({'bufferView':len(g['bufferViews'])-1,'componentType':5126,'count':len(arr),'type':'VEC3'});return len(g['accessors'])-1
for name in hair:
 o=offsets[name];length=len(scene[name][0]);meshes[name]['attributes']['COLOR_0']=add_color(c[o:o+length])
g['asset']['generator']='P166 Blender mesh finish + visible multiview source color feedback';g['buffers'][0]['byteLength']=len(b);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);dst.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(b))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(b),b'BIN\0')+b)
report={'source':src.name,'output':dst.name,'pixels':count,'activeVertices':int(active.sum()),'views':diagnostics,'visibleHairRGBMAE_before':base_err*255,'visibleHairRGBMAE_after':best[0]*255,'iterations':len(history)-1,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'releaseApproved':False};dst.with_suffix('.feedback.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
