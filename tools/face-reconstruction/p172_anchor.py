"""P172 extend P171 tapered strands to head surface, retain original exterior guide.
The root is fixed to unanimated hair_root. This is a review candidate."""
from p169_eye_root import *
from scipy.sparse import coo_matrix
norm=normals
v,f,c,d=base['hair_fused'];p,pf,pc,pd=base['hair_swept_fibers'];h,hf,hc,hd=base['head_neck'];assert not d and not pd and len(p)%104==0
N=len(p)//104;rings=p.reshape(N,13,8,3);colors=pc.reshape(N,13,8,3).mean(2);centers=rings.mean(2);hn=norm(h,hf);ht=cKDTree(h);dist,ix=ht.query(centers[:,0]);root=h[ix]-hn[ix]*.00025;mid=root*.48+centers[:,0]*.52
nd=norm(v,f);dd,ii=ht.query(v);direction=unit(h[ii]-v);outer=(nd*unit(v-np.array([0,.123,-.023]))).sum(1);near=cKDTree(centers.reshape(-1,3)).query(v)[0];weight=np.clip((outer-.05)/.65,0,1)*np.exp(-(near/.0024)**2)*np.clip((dd-.001)/.004,0,1)*np.clip((v[:,1]-.025)/.035,0,1)
rr=np.concatenate([f[:,0],f[:,1],f[:,2],f[:,1],f[:,2],f[:,0]]);cc=np.concatenate([f[:,1],f[:,2],f[:,0],f[:,0],f[:,1],f[:,2]])
A=coo_matrix((np.ones(len(rr)),(rr,cc)),shape=(len(v),len(v))).tocsr();A.data[:]=1;A=A.multiply(1/np.maximum(np.asarray(A.sum(1)),1)).tocsr();field=direction*weight[:,None];orig=field.copy()
for i in range(6):field=.8*(A@field)+.2*orig
ringrad=rings-centers[:,:,None,:];r1=np.linalg.norm(ringrad[:,:,0],axis=2);r2=np.linalg.norm(ringrad[:,:,2],axis=2);axis1=unit(ringrad[:,:,0].reshape(-1,3)).reshape(N,13,3);axis2=unit(ringrad[:,:,2].reshape(-1,3)).reshape(N,13,3)
raw=src.read_bytes();n=struct.unpack_from('<I',raw,12)[0];g0=json.loads(raw[20:20+n]);buf0=raw[28+n:];mp0={m['name']:m['primitives'][0] for m in g0['meshes']};fp0=mp0['hair_swept_fibers'];hp0=mp0['hair_fused']
def read(i):
 a=g0['accessors'][i];bv=g0['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);k={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],k),dtype=dt,buffer=buf0,offset=bv.get('byteOffset',0)+a.get('byteOffset',0),strides=(bv.get('byteStride',k*dt.itemsize),dt.itemsize)).copy()
joints=read(fp0['attributes']['JOINTS_0']).reshape(N,13,8,4)[:,:,0];weights=read(fp0['attributes']['WEIGHTS_0']).reshape(N,13,8,4)[:,:,0]
j0=g0['skins'][0]['joints'][0];assert g0['nodes'][j0]['name']=='hair_root' and all(k['target']['node']!=j0 for a in g0['animations'] for k in a['channels'])
headj=np.zeros((N,4),dtype=joints.dtype);headw=np.zeros((N,4),dtype=weights.dtype);headw[:,0]=1
def make(sides,nr,recess):
 sel=np.rint(np.linspace(0,12,nr)).astype(int);L=nr+2;angles=np.arange(sides)*2*np.pi/sides
 cen=np.concatenate([root[:,None],mid[:,None],centers[:,sel]],1);a1=np.concatenate([axis1[:,:1],axis1[:,:1],axis1[:,sel]],1);a2=np.concatenate([axis2[:,:1],axis2[:,:1],axis2[:,sel]],1);rad1=np.concatenate([r1[:,:1]*.46,r1[:,:1]*.7,r1[:,sel]],1);rad2=np.concatenate([r2[:,:1]*.46,r2[:,:1]*.7,r2[:,sel]],1)
 tangent=unit(centers[:,0]-root);u=unit(axis1[:,0]-tangent*(axis1[:,0]*tangent).sum(1)[:,None]);u2=unit(np.cross(tangent,u));a1[:,:2]=u[:,None];a2[:,:2]=u2[:,None]
 q=(cen[:,:,None,:]+rad1[:,:,None,None]*np.cos(angles)[None,None,:,None]*a1[:,:,None,:]+rad2[:,:,None,None]*np.sin(angles)[None,None,:,None]*a2[:,:,None,:]).reshape(-1,3).astype('f4')
 one=[]
 for k in range(L-1):
  for j in range(sides):
   a=k*sides+j;b=k*sides+(j+1)%sides;one.extend([[a,b,a+sides],[b,b+sides,a+sides]])
 one.extend([[0,j+1,j] for j in range(1,sides-1)]);end=(L-1)*sides;one.extend([[end,end+j,end+j+1] for j in range(1,sides-1)])
 ff=(np.array(one,'i4')[None]+np.arange(N)[:,None,None]*(L*sides)).reshape(-1,3)
 if np.mean((norm(q,ff)*(q-cen.repeat(sides,axis=1).reshape(-1,3))).sum(1))<0:ff=ff[:,[0,2,1]]
 col=np.concatenate([colors[:,:1]*.73,colors[:,:1]*.86,colors[:,sel]],1).repeat(sides,axis=1).reshape(-1,3).astype('f4');js=np.concatenate([headj[:,None],joints[:,:1],joints[:,sel]],1).repeat(sides,axis=1).reshape(-1,4);ws=np.concatenate([headw[:,None],weights[:,:1],weights[:,sel]],1).repeat(sides,axis=1).reshape(-1,4)
 support=(v+field*recess).astype('f4');sc=dict(base);sc['hair_fused']=(support,f,c,d);sc['hair_swept_fibers']=(q,ff,col,pd);return sc,js,ws,cen
bm,_=evaluate(base);cl=closed(base);assert all(x==0 for x in cl.values());logs=[];best=None
for sides,nr,recess in [(4,9,0),(6,9,0),(4,11,.0005),(6,9,.00075),(6,11,.0015),(6,11,.0025),(6,13,.004)]:
 sc,j,w,cen=make(sides,nr,recess);m,_=evaluate(sc);worst=min(m[k]['hair']-bm[k]['hair'] for k in m);ear=min(m[k].get('ear',0)-bm[k].get('ear',0) for k in m);ok=all(m[k]['holes']<=bm[k]['holes'] for k in m) and worst>=-.006 and ear>=-.007 and min(eyes(sc))>=.95 and closed(sc)==cl
 entry={'sides':sides,'surfaceRings':nr,'recessMM':recess*1000,'triangles':len(sc['hair_swept_fibers'][1]),'worstHairIoUChange':worst,'worstEarIoUChange':ear,'supportGapMM':float(np.average(ht.query(sc['hair_fused'][0])[0],weights=weight)*1000),'metrics':m,'passed':bool(ok)};logs.append(entry);print(json.dumps(entry),flush=True)
 if ok and (best is None or (recess,-entry['triangles'])>best[0]):best=((recess,-entry['triangles']),sc,j,w,cen,entry)
if best is None:raise RuntimeError('no candidate passed')
_,sc,j,w,cen,entry=best;g=copy.deepcopy(g0);buf=bytearray(buf0);mp={m['name']:m['primitives'][0] for m in g['meshes']};hp=mp['hair_fused'];fp=mp['hair_swept_fibers']
def add(x,oldid,lim=False):
 a=copy.deepcopy(g['accessors'][oldid]);dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);x=np.ascontiguousarray(x,dtype=dt);buf.extend(b'\0'*(-len(buf)%4));o=len(buf);buf.extend(x.tobytes());g['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':x.nbytes});a.update(bufferView=len(g['bufferViews'])-1,count=len(x));a.pop('byteOffset',None);a.pop('min',None);a.pop('max',None)
 if lim:a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
 g['accessors'].append(a);return len(g['accessors'])-1
q=sc['hair_fused'][0];hp['attributes']['POSITION']=add(q,hp['attributes']['POSITION'],True);oldn=read(hp0['attributes']['NORMAL']);change=np.linalg.norm(q-v,axis=1)>1e-7;newn=norm(q,f);oldn[change]=unit(oldn[change]*.75+newn[change]*.25);hp['attributes']['NORMAL']=add(oldn,hp['attributes']['NORMAL'])
q,ff,col,_=sc['hair_swept_fibers'];at=fp['attributes']
for k,x in [('POSITION',q),('NORMAL',norm(q,ff)),('COLOR_0',col),('JOINTS_0',j),('WEIGHTS_0',w)]:at[k]=add(x,at[k],k=='POSITION')
fp['indices']=add(ff.reshape(-1,1),fp['indices']);assert g['animations']==g0['animations'] and g['skins']==g0['skins'] and np.allclose(w.sum(1),1,atol=1e-5)
g['asset']['generator']='P172 scalp anchored tapered groom with reduced tube tessellation';g['buffers'][0]['byteLength']=len(buf);js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);dst=Path(sys.argv[2]).resolve();dst.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf)
actual=load(dst);assert closed(actual)==cl and min(eyes(actual))>=.95;assert all(all(np.array_equal(a,b) for a,b in zip(actual[k][:3],base[k][:3])) and all(np.array_equal(actual[k][3][t],base[k][3][t]) for t in base[k][3]) for k in base if not k.startswith('hair_'))
report={'selected':entry,'candidates':logs,'strands':N,'rootDistanceBeforeMM':float(dist.mean()*1000),'rootDistanceAfterMM':float(ht.query(cen[:,0])[0].mean()*1000),'supportGapBeforeMM':float(np.average(dd,weights=weight)*1000),'oldTriangles':sum(len(x[1]) for x in base.values()),'newTriangles':sum(len(x[1]) for x in actual.values()),'eyes':eyes(actual),'closure':cl,'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'bytes':dst.stat().st_size,'releaseApproved':False};dst.with_suffix('.audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
