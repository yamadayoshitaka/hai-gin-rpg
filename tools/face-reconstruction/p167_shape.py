from p167_metrics import *
from scipy.ndimage import binary_erosion
from scipy.spatial import cKDTree
from p167_detail import remodel_lid,reconstruct
def hair_field(sc):
 v,f,c,d=sc['hair_fused'];delta=np.zeros_like(v);weight=np.zeros(len(v));stats={}
 for key,a,o,s,ref,hm,fm,pm in viewdata:
  _,_,ids=render(sc,a,W=hm.shape[1],H=hm.shape[0],scale=s,off=o);ns=list(sc);h=ids==ns.index('head_neck');hair=np.isin(ids,[i for i,k in enumerate(ns) if k.startswith('hair_')]);missing=binary_erosion(binary_fill_holes(hair),iterations=1)&hm&h
  xy,z=proj(v,a,o,s);hd,ht,hb=raster(xy,z,f.astype('i4'),*hm.shape);hv,hf=sc['head_neck'][:2];hx,hz=proj(hv,a,o,s);sd,st,sb=raster(hx,hz,hf.astype('i4'),*hm.shape);ok=missing&(ht>=0)&(st>=0);gap=np.clip(sd[ok]-hd[ok]+1.2,0,16);t=f[ht[ok]];bb=hb[ok];ww=np.c_[1-bb.sum(1),bb];cam=np.array([np.sin(np.deg2rad(a)),0,np.cos(np.deg2rad(a))]);stats[key]=[int(missing.sum()),int(ok.sum())]
  for i in range(3):
   np.add.at(delta,t[:,i],ww[:,i,None]*gap[:,None]*cam);np.add.at(weight,t[:,i],ww[:,i])
 good=weight>1e-5;delta[good]/=weight[good,None];q=np.zeros_like(delta)
 if good.sum()>=6:
  dist,ix=cKDTree(v[good]*1000).query(v*1000,k=6);w=np.exp(-(dist/4)**2);q=(delta[good][ix]*w[:,:,None]).sum(1)/np.maximum(w.sum(1)[:,None],1e-8);q*=np.exp(-(dist[:,0]/5)**2)[:,None];q[good]=delta[good]
 print('HAIR FIELD',stats,flush=True);return q/1000
def hair_scene(sc,field,alpha):
 out=dict(sc);v,f,c,d=sc['hair_fused'];out['hair_fused']=((v+field*alpha).astype('f4'),f,c,d);n='hair_swept_fibers';p,ff,cc,dd=sc[n];dist,idx=cKDTree(v).query(p);out[n]=((p+field[idx]*np.exp(-(dist/.005)**2)[:,None]*alpha).astype('f4'),ff,cc,dd);return out
def face_shape(sc,kind,amp):
 out=dict(sc);v,f,c,d=sc['head_neck']
 def warp(p):
  x,y,z=(p*1000).T
  if kind=='nose':w=np.exp(-(x/13)**4-((y-74)/25)**4-((z-83)/24)**4);q=np.c_[np.zeros(len(p)),np.zeros(len(p)),w*amp]
  else:w=np.exp(-((abs(x)-46)/20)**4-((y-79)/20)**4-((z-62)/23)**4);q=np.c_[-np.sign(x)*w*amp*.35,np.zeros(len(p)),w*amp]
  return (p+q/1000).astype('f4')
 q=warp(v);out['head_neck']=(q,f,c,{k:warp(v+dv)-q for k,dv in d.items()});return out
def eye_scene(sc,p):
 out=dict(sc)
 for n in sc:
  if n.startswith('lid_'):out[n]=remodel_lid(n,*p)
 return out
def ear_scene(sc,n,p):
 out=dict(sc);v,f,c,d=sc[n];out[n]=(reconstruct(n,*p),f,c,d);return out
def measure(sc):
 m,_=evaluate(sc);cl=closure(sc);center=sc['oral_cavity'][0].mean(0)*1000
 for ang in (0,35,-35):
  for state in ('','M'):
   _,ct,_=render(sc,ang,state,W=320,H=240,scale=3.4,off=np.array([160,110+center[1]*3.4]));cl[f'{ang}_{state or "N"}_oral_zoom']=sum(v for k,v in ct.items() if k.startswith(('teeth_','tongue')))
 n,a,o,s,ref,hm,fm,pm=viewdata[0];_,_,ids=render(sc,a,W=hm.shape[1],H=hm.shape[0],scale=s,off=o);ns=list(sc);pred=np.isin(ids,[i for i,k in enumerate(ns) if k.startswith('eye_')]);e=[iou(pred&((np.arange(hm.shape[1])[None,:]<220) if i==0 else (np.arange(hm.shape[1])[None,:]>=220)),poly(hm.shape,pts)) for i,pts in enumerate(parts['front']['eye'])];return m,cl,e
def search(sc):
 bm,bc,be=measure(sc);logs=[];selected=[];original={'metrics':bm,'closure':bc,'eyes':be}
 def choose(stage,opts):
  nonlocal sc,bm,bc,be
  best=None
  for param,trial in opts:
   m,cl,e=measure(trial);worst=min(m[n][k]-val for n,vs in bm.items() for k,val in vs.items() if k!='holes');ok=worst>=-.002 and all(m[n]['holes']<=bm[n]['holes'] for n in m) and all(cl[k]<=bc[k] for k in cl) and min(np.array(e)-be)>=-.002
   if stage=='hair':score=sum(bm[n]['holes']-m[n]['holes'] for n in m)+100*sum(m[n]['hair']-bm[n]['hair'] for n in m)
   elif stage=='eyes':score=min(np.array(e)-be)*2+sum(np.array(e)-be)
   elif stage.startswith('ear'):score=sum(m[n].get('ear',0)-bm[n].get('ear',0) for n in m)
   elif stage=='nose':score=m['side']['nose']-bm['side']['nose']
   else:score=sum(m[n].get('face',0)-bm[n].get('face',0) for n in m)
   item={'stage':stage,'parameter':param,'metrics':m,'closure':cl,'eyes':e,'worst':worst,'score':float(score),'pass':bool(ok and score>1e-7)};logs.append(item);print(stage,param,'score',round(score,5),'worst',round(worst,5),'eye',np.round(e,4),'holes',sum(m[n]['holes'] for n in m),'pass',item['pass'],flush=True)
   if item['pass'] and (best is None or score>best[0]):best=(score,trial,m,cl,e,item)
  if best:_,sc,bm,bc,be,item=best;selected.append(item);print('SELECT',stage,item['parameter'],flush=True)
 field=hair_field(sc);choose('hair',[(a,hair_scene(sc,field,a)) for a in (.5,1,1.5,2)])
 choose('eyes',[(p,eye_scene(sc,p)) for p in ((.5,.5,0),(.75,1,0),(1,1,0),(1,.65,-.15))])
 for n in ('ear_L','ear_R'):choose(n,[(p,ear_scene(sc,n,p)) for p in ((.65,0,0,0,0),(.85,0,0,0,.8),(.75,-4,0,0,.8),(.8,0,4,0,.8))])
 for kind in ('nose','cheek'):choose(kind,[(p,face_shape(sc,kind,p)) for p in (-3,-1.5,1.5,3)])
 return sc,{'baseline':original,'selected':selected,'candidates':logs,'final':{'metrics':bm,'closure':bc,'eyes':be}}
if __name__=='__main__':
 sc,report=search(base);(R/'p167_search.json').write_text(json.dumps(report,indent=2));print('FINAL',report['final'],flush=True)
 raw=src.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=bytearray(raw[28+n:]);old=copy.deepcopy(g)
 def add(v,lim=True):
  v=np.asarray(v,dtype='<f4');buf.extend(b'\0'*(-len(buf)%4));o=len(buf);buf.extend(v.tobytes());g['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':v.nbytes});a={'bufferView':len(g['bufferViews'])-1,'componentType':5126,'count':len(v),'type':'VEC3'}
  if lim:a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
  g['accessors'].append(a);return len(g['accessors'])-1
 for mesh in g['meshes']:
  name=mesh['name'];v,f,c,d=base[name];q,_,_,dd=sc[name];p=mesh['primitives'][0]
  if np.array_equal(v,q):continue
  p['attributes']['POSITION']=add(q);nn=np.zeros_like(q);cross=np.cross(q[f[:,1]]-q[f[:,0]],q[f[:,2]]-q[f[:,0]])
  for i in range(3):np.add.at(nn,f[:,i],cross)
  ai=g['accessors'][p['attributes']['NORMAL']];bv=g['bufferViews'][ai['bufferView']];on=np.ndarray((len(q),3),dtype='<f4',buffer=buf,offset=bv.get('byteOffset',0)+ai.get('byteOffset',0),strides=(bv.get('byteStride',12),4)).copy();changed=np.linalg.norm(q-v,axis=1)>1e-7;nn=nn/np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-12);on[changed]=nn[changed];p['attributes']['NORMAL']=add(on,False)
  for t,key in zip(p.get('targets',[]),d):
   if not np.array_equal(dd[key],d[key]):t['POSITION']=add(dd[key]);t.pop('NORMAL',None)
 assert old['animations']==g['animations'] and old['skins']==g['skins'];g['asset']['generator']='P167 original reference part regression after Blender';g['buffers'][0]['byteLength']=len(buf);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);out=Path(sys.argv[2]);out.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf);actual=load(out);assert measure(actual)[1]==report['final']['closure'];print('EXPORTED',out,out.stat().st_size,hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
