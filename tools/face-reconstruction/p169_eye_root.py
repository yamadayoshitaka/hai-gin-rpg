"""Retraced eyelid aperture and underside root contact regression. Review only."""
from p167_metrics import *
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
pts=[[(156,169),(162,166),(169,164),(177,163),(185,164),(191,166),(196,169),(199,172),(195,173),(188,174),(180,175),(174,175),(167,173),(162,171)],[(244,172),(248,168),(254,165),(261,163),(269,163),(276,164),(283,167),(289,171),(285,172),(279,174),(270,175),(262,174),(253,173),(248,172)]]
masks=[poly((432,432),p) for p in pts]
def eyes(sc):
 _,_,ids=render(sc,0,W=432,H=432,scale=1.5,off=np.array([220,327]))
 return [iou(ids==list(sc).index('eye_'+t),masks[i]) for i,t in enumerate(('L','R'))]
def closed(sc):
 r=closure(sc);c=sc['oral_cavity'][0].mean(0)*1000
 for a in (0,35,-35):
  for st in ('','M'):
   _,ct,_=render(sc,a,st,W=320,H=240,scale=3.4,off=np.array([160,110+c[1]*3.4]));r[f'{a}_{st}_zoom']=sum(v for k,v in ct.items() if k.startswith(('teeth_','tongue')))
 return r
def unit(x):return x/np.maximum(np.linalg.norm(x,axis=1,keepdims=True),1e-12)
def normals(v,f):
 n=np.zeros_like(v);cr=np.cross(v[f[:,1]]-v[f[:,0]],v[f[:,2]]-v[f[:,0]])
 for i in range(3):np.add.at(n,f[:,i],cr)
 return unit(n)
def eyelid(sc,tag,amount,margin,depth,feedback):
 out=dict(sc);idx=('L','R').index(tag);target=masks[idx];_,_,ids=render(sc,0,W=432,H=432,scale=1.5,off=np.array([220,327]));pred=ids==list(sc).index('eye_'+tag);xs=np.where(target.any(0)&pred.any(0) if feedback else target.any(0))[0]
 if not len(xs):return out
 ev=sc['eye_'+tag][0]*1000;ec=(ev.min(0)+ev.max(0))/2;rad=(ev.max(0)-ev.min(0))/2
 def globe(x,y):return ec[2]+rad[2]*np.sqrt(np.maximum(.005,1-((x-ec[0])/rad[0])**2-((y-ec[1])/rad[1])**2))
 for up in (True,False):
  name='lid_'+tag+('_upper' if up else '_lower');v,f,c,d=sc[name];old=v.reshape(12,-1,3)*1000;rim=old[-1];xx=220+1.5*rim[:,0];fn=np.min if up else np.max
  b=np.array([fn(np.where(target[:,x])[0]) for x in xs],float)
  if feedback:
   b-=np.array([fn(np.where(pred[:,x])[0]) for x in xs]);dy=-np.interp(xx,xs,gaussian_filter1d(b,.6),left=0,right=0)/1.5*amount
  else:dy=((327-np.interp(xx,xs,gaussian_filter1d(b,.65))-(margin if up else -margin))/1.5-rim[:,1])*amount
  dz=globe(rim[:,0],rim[:,1]+dy)-globe(rim[:,0],rim[:,1])+depth;delta=np.c_[np.zeros(len(dy)),dy,dz];q=old+np.linspace(0,1,12)[:,None,None]**1.25*delta[None,:,:];q[:,0]=old[:,0];q[:,-1]=old[:,-1];p=(q.reshape(-1,3)/1000).astype('f4');out[name]=(p,f,c,{k:(v+dv-p).astype('f4') if k=='blink' else dv.copy() for k,dv in d.items()})
 return out
def lower(sc,ang,elev):
 a,e=np.deg2rad([ang,elev]);cam=np.array([np.sin(a)*np.cos(e),np.sin(e),np.cos(a)*np.cos(e)]);right=np.array([np.cos(a),0,-np.sin(a)]);up=np.cross(cam,right);P=np.array([right*1.5,-up*1.5]);off=np.array([240,265])-np.array([0,90,0])@P.T;depth=np.full((530,480),-1e6);ids=np.full((530,480),-1,np.int16);tri=np.full((530,480),-1,np.int32)
 for i,(n,(v,f,c,d)) in enumerate(sc.items()):
  dep,t,_=raster(v*1000@P.T+off,v*1000@cam,f.astype('i4'),530,480);ok=(t>=0)&(dep>depth);depth[ok]=dep[ok];ids[ok]=i;tri[ok]=t[ok]
 return ids,tri
def hair_root(sc,bm,cl,logs):
 v,f,c,d=sc['hair_fused'];h=sc['head_neck'][0];tree=cKDTree(h);dist,idx=tree.query(v);nv=normals(v,f);toward=unit(h[idx]-v);inner=(nv*toward).sum(1);visible=np.zeros(len(v),bool);under=np.zeros(len(v),bool)
 for name,a,o,s,ref,hm,fm,pm in viewdata:
  _,_,ids=render(sc,a,W=hm.shape[1],H=hm.shape[0],scale=s,off=o);xy,z=proj(v,a,o,s);_,t,_=raster(xy,z,f.astype('i4'),*hm.shape);visible[f[t[(ids==list(sc).index('hair_fused'))&(t>=0)]].ravel()]=True
 for a in (0,35,-35):
  ids,t=lower(sc,a,-40);under[f[t[(ids==list(sc).index('hair_fused'))&(t>=0)]].ravel()]=True
 sel=under&(inner>.25)&(dist>.002)&(v[:,1]>.11)
 if not sel.any():return sc
 near=cKDTree(v[visible]).query(v)[0];w=np.clip((near-.0005)/.002,0,1)*np.clip((inner-.15)/.55,0,1)*np.clip((v[:,1]-.105)/.025,0,1)*np.clip((dist-.0007)/.002,0,1);outer=visible&(inner<-.4);_,ix=cKDTree(v[outer]).query(v,k=5);oc=c[outer][ix].mean(1);p,ff,fc,fd=sc['hair_swept_fibers'];dd,ii=cKDTree(v).query(p)
 best=(float(dist[sel].mean()),sc)
 for k in (.25,.5,.75,1):
  delta=(h[idx]-v)*w[:,None]*k*np.clip((dist-.0006)/np.maximum(dist,1e-9),0,1)[:,None];q=(v+delta).astype('f4');trial=dict(sc);trial['hair_fused']=(q,f,(c+(oc-c)*(w*.35*k)[:,None]).astype('f4'),d);trial['hair_swept_fibers']=((p+delta[ii]*np.exp(-(dd/.003)**2)[:,None]).astype('f4'),ff,fc,fd);m,_=evaluate(trial);gap=float(tree.query(q)[0][sel].mean());ok=all(m[n]['holes']<=bm[n]['holes'] and m[n]['hair']>=bm[n]['hair']-.002 for n in m) and closed(trial)==cl;logs.append({'rootStrength':k,'gapMM':gap*1000,'pass':ok})
  if ok and gap<best[0]:best=(gap,trial)
 return best[1]
def export(sc,out):
 raw=src.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n]);buf=bytearray(raw[28+n:]);old=copy.deepcopy(g)
 def add(v,lim=True):
  v=np.asarray(v,dtype='<f4');buf.extend(b'\0'*(-len(buf)%4));o=len(buf);buf.extend(v.tobytes());g['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':v.nbytes});a={'bufferView':len(g['bufferViews'])-1,'componentType':5126,'count':len(v),'type':'VEC3'}
  if lim:a.update(min=v.min(0).tolist(),max=v.max(0).tolist())
  g['accessors'].append(a);return len(g['accessors'])-1
 for mesh in g['meshes']:
  name=mesh['name'];v,f,c,d=base[name];q,_,cc,dd=sc[name];p=mesh['primitives'][0]
  if not np.array_equal(c,cc):p['attributes']['COLOR_0']=add(cc,False)
  if np.array_equal(v,q):continue
  p['attributes']['POSITION']=add(q);nn=normals(q,f);ai=g['accessors'][p['attributes']['NORMAL']];bv=g['bufferViews'][ai['bufferView']];on=np.ndarray((len(q),3),dtype='<f4',buffer=buf,offset=bv.get('byteOffset',0)+ai.get('byteOffset',0),strides=(bv.get('byteStride',12),4)).copy();changed=np.linalg.norm(q-v,axis=1)>1e-7;on[changed]=nn[changed];p['attributes']['NORMAL']=add(on,False)
  for t,key in zip(p.get('targets',[]),d):
   if not np.array_equal(dd[key],d[key]):t['POSITION']=add(dd[key]);t.pop('NORMAL',None)
 assert old['animations']==g['animations'] and old['skins']==g['skins'];g['asset']['generator']='P169 retraced eyes and root contact';g['buffers'][0]['byteLength']=len(buf);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);out.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
if __name__=='__main__':
 cl=closed(base);assert all(v==0 for v in cl.values()),cl;bm,_=evaluate(base);sc=dict(base);logs=[]
 for iteration in range(4):
  for i,tag in enumerate(('L','R')):
   current=eyes(sc)[i];best=(current,sc)
   candidates=[(1,m,d,False) for m in (-1.1,-.9,-.7,-.5) for d in (.3,.5)] if iteration==0 else [(a,0,d,True) for a in (.65,.8,1,1.3) for d in (0,.1)]
   for a,m,d,fb in candidates:
    q=eyelid(sc,tag,a,m,d,fb);v=eyes(q)[i];ok=v>best[0] and closed(q)==cl
    logs.append({'iteration':iteration,'eye':tag,'params':[a,m,d,fb],'iou':v,'pass':ok})
    if ok:best=(v,q)
   sc=best[1]
  print('iteration',iteration,eyes(sc),flush=True)
  if min(eyes(sc))>=.95:break
 sc=hair_root(sc,bm,cl,logs);out=Path(sys.argv[2]).resolve();export(sc,out);actual=load(out);assert closed(actual)==cl
 report={'baselineEyes':eyes(base),'eyes':eyes(actual),'closure':cl,'hairBefore':bm,'hairAfter':evaluate(actual)[0],'candidates':logs,'eyeTargetMet':min(eyes(actual))>=.95,'releaseApproved':False,'sha256':hashlib.sha256(out.read_bytes()).hexdigest()}
 out.with_suffix('.audit.json').write_text(json.dumps(report,indent=2));print('P169',report['eyes'],report['eyeTargetMet'],report['sha256'],flush=True)
