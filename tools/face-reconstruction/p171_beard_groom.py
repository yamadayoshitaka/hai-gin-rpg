"""P171 beard-style fiber reconstruction; original hairstyle guides and protected face."""
from p169_eye_root import *
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree
norm=normals
v,f,c,d=base['hair_fused'];p,pf,pc,pd=base['hair_swept_fibers'];h=base['head_neck'][0];assert not d and not pd
n=norm(v,f);rad=unit(v-np.array([0,.123,-.023]));dot=(n*rad).sum(1);dist,hi=cKDTree(h).query(v);ids=np.flatnonzero((dot>.40)&(v[:,1]>.035)&(dist>.001));tree=cKDTree(v[ids]);_,ix=tree.query(v[ids],k=12);gn=unit(n[ids[ix]].mean(1));rng=np.random.default_rng(171)
perm=rng.permutation(ids);_,uniq=np.unique(np.floor(v[perm]/.0018).astype('i4'),axis=0,return_index=True);seeds=perm[np.sort(uniq)][:3400];N=len(seeds);q=v[seeds].copy();paths=[];ns=[];colors=[];idxs=[];alive=np.ones(N,bool);step=rng.uniform(.0017,.003,N)
for i in range(13):
 dd,j=tree.query(q,k=5);ne=ids[j];w=1/np.maximum(dd,.0002)**2;w/=w.sum(1)[:,None];pos=(v[ne]*w[:,:,None]).sum(1);no=unit((gn[j]*w[:,:,None]).sum(1));co=(c[ne]*w[:,:,None]).sum(1);paths.append(pos);ns.append(no);colors.append(co);idxs.append(ne[:,0]);x,y,z=pos.T;front=np.clip((z-.012)/.058,0,1);side=np.clip((abs(x)-.052)/.035,0,1);flow=np.c_[.34*np.sign(x)*(front+.15),.75*front-.38-.30*side,-np.ones(N)];t=unit(flow-no*(flow*no).sum(1)[:,None]);q=pos+t*step[:,None];alive&=(dd[:,0]<.007)&(pos[:,1]>.030)
paths=np.stack(paths,1);ns=np.stack(ns,1);colors=np.stack(colors,1);idxs=np.stack(idxs,1);seg=np.linalg.norm(np.diff(paths,axis=1),axis=2);ok=alive&(seg.min(1)>.00020)&(seg.max(1)<.006)&(seg.sum(1)>.012);paths=gaussian_filter1d(paths[ok],.65,axis=1,mode='nearest');ns=ns[ok];colors=colors[ok];idxs=idxs[ok];assert len(paths)>0
lengthMM=float(np.mean(np.linalg.norm(np.diff(paths,axis=1),axis=2).sum(1))*1000)
rootw=np.clip((dot-.05)/.6,0,1)*np.clip((dist-.001)/.004,0,1)*np.clip((v[:,1]-.025)/.04,0,1);t=np.linspace(0,1,13);angles=np.arange(8)*2*np.pi/8
one=[]
for k in range(12):
 for j in range(8):a=k*8+j;b=k*8+(j+1)%8;one.extend([[a,b,a+8],[b,b+8,a+8]])
one.extend([[0,j+1,j] for j in range(1,7)]);one.extend([[96,96+j,96+j+1] for j in range(1,7)])
def make(num,width,depth,recess):
 N=min(num,len(paths));pa=paths[:N];no=ns[:N];co=colors[:N];ix=idxs[:N];rg=np.random.default_rng(1171);wid=rg.uniform(width*.65,width*1.35,N);th=rg.uniform(depth*.65,depth*1.35,N);lift=(.00025+.00075*np.sin(np.pi*t*.90))[None,:]-recess*np.exp(-t[None,:]*13);pts=pa+no*lift[:,:,None];T=unit(np.gradient(pts,axis=1).reshape(-1,3)).reshape(N,13,3);S=unit(np.cross(T,no).reshape(-1,3)).reshape(N,13,3);U=unit(np.cross(S,T).reshape(-1,3)).reshape(N,13,3);r=(.60+.40*np.sin(np.pi*t))*((1-t)**.6*.97+.03);q=pts[:,:,None,:]+r[None,:,None,None]*(wid[:,None,None,None]*np.cos(angles)[None,None,:,None]*S[:,:,None,:]+th[:,None,None,None]*np.sin(angles)[None,None,:,None]*U[:,:,None,:]);q=q.reshape(-1,3).astype('f4');ff=(np.array(one,'i4')[None]+np.arange(N)[:,None,None]*104).reshape(-1,3)
 if np.mean((norm(q,ff)*(q-pts.repeat(8,axis=1).reshape(-1,3))).sum(1))<0:ff=ff[:,[0,2,1]]
 shade=rg.uniform(.67,1.25,N)[:,None,None]*(.72+.28*np.sin(t*np.pi/2))[None,:,None];cc=np.clip(co*shade,.02,1).repeat(8,axis=1).reshape(-1,3).astype('f4');guide=ix.repeat(8,axis=1).ravel();support=(v-n*recess*rootw[:,None]).astype('f4');sc=dict(base);sc['hair_fused']=(support,f,c,d);sc['hair_swept_fibers']=(q,ff,cc,pd);return sc,guide,N
bm,_=evaluate(base);cl=closed(base);assert all(x==0 for x in cl.values()) and min(eyes(base))>=.95
logs=[];best=None
for N,w,dep,r in [(1600,.00023,.00012,.00035),(2400,.00030,.00016,.00045),(3400,.00034,.00018,.00055),(3400,.00038,.00021,.00025)]:
 sc,guide,num=make(N,w,dep,r);m,_=evaluate(sc);ok=closed(sc)==cl and min(eyes(sc))>=.95 and all(m[k]['holes']<=bm[k]['holes'] and m[k]['hair']>=bm[k]['hair']-.006 for k in m);err=sum(m[k]['hair']-bm[k]['hair'] for k in m);entry={'requested':N,'strands':num,'widthMM':w*1000,'depthMM':dep*1000,'supportRecessMM':r*1000,'metrics':m,'passed':bool(ok)};logs.append(entry);print(json.dumps(entry),flush=True)
 if ok and (best is None or num>best[0] or (num==best[0] and err>best[1])):best=(num,err,sc,guide,entry)
if best is None:raise RuntimeError('No candidate passed')
num,err,sc,guide,entry=best
raw=src.read_bytes();n0=struct.unpack_from('<I',raw,12)[0];g=json.loads(raw[20:20+n0]);buf=bytearray(raw[28+n0:]);old=copy.deepcopy(g);meshes={m['name']:m['primitives'][0] for m in g['meshes']}
def read(i):
 a=g['accessors'][i];bv=g['bufferViews'][a['bufferView']];dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);k={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']];return np.ndarray((a['count'],k),dtype=dt,buffer=buf,offset=bv.get('byteOffset',0)+a.get('byteOffset',0),strides=(bv.get('byteStride',k*dt.itemsize),dt.itemsize)).copy()
def add(x,oldid,lim=False):
 a=copy.deepcopy(g['accessors'][oldid]);dt=np.dtype({5126:'<f4',5125:'<u4',5123:'<u2',5121:'u1'}[a['componentType']]);x=np.ascontiguousarray(x,dtype=dt);buf.extend(b'\0'*(-len(buf)%4));o=len(buf);buf.extend(x.tobytes());g['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':x.nbytes});a.update(bufferView=len(g['bufferViews'])-1,count=len(x));a.pop('byteOffset',None);a.pop('min',None);a.pop('max',None)
 if lim:a.update(min=x.min(0).tolist(),max=x.max(0).tolist())
 g['accessors'].append(a);return len(g['accessors'])-1
hp=meshes['hair_fused'];q=sc['hair_fused'][0];hp['attributes']['POSITION']=add(q,hp['attributes']['POSITION'],True)
fp=meshes['hair_swept_fibers'];q,ff,cc,_=sc['hair_swept_fibers'];at=fp['attributes'];assert g['accessors'][fp['indices']]['componentType']==5125
for k,arr in [('POSITION',q),('NORMAL',norm(q,ff)),('COLOR_0',cc),('JOINTS_0',read(hp['attributes']['JOINTS_0'])[guide]),('WEIGHTS_0',read(hp['attributes']['WEIGHTS_0'])[guide])]:at[k]=add(arr,at[k],k=='POSITION')
fp['indices']=add(ff.reshape(-1,1),fp['indices']);mat=copy.deepcopy(g['materials'][fp['material']]);mat['name']='P171 fine silver hair groom (beard-style tapered fibers)';mat['pbrMetallicRoughness']['roughnessFactor']=.77;g['materials'].append(mat);fp['material']=len(g['materials'])-1
assert old['animations']==g['animations'] and old['skins']==g['skins'];g['buffers'][0]['byteLength']=len(buf);g['asset']['generator']='P171 beard-method dense tapered hair reconstruction';js=json.dumps(g,separators=(',',':')).encode();js+=b' '*(-len(js)%4);dst=Path(sys.argv[2]).resolve();dst.write_bytes(struct.pack('<4sII',b'glTF',2,28+len(js)+len(buf))+struct.pack('<I4s',len(js),b'JSON')+js+struct.pack('<I4s',len(buf),b'BIN\0')+buf);actual=load(dst);assert closed(actual)==cl and min(eyes(actual))>=.95
assert all(all(np.array_equal(x,y) for x,y in zip(base[k][:3],actual[k][:3])) and all(np.array_equal(base[k][3][n],actual[k][3][n]) for n in base[k][3]) for k in base if not k.startswith('hair_'))
report={'selected':entry,'candidates':logs,'eyes':eyes(actual),'closure':cl,'meanPathLengthMM':lengthMM,'oldHairTriangles':len(f)+len(pf),'newHairTriangles':len(f)+len(ff),'sha256':hashlib.sha256(dst.read_bytes()).hexdigest(),'bytes':dst.stat().st_size,'releaseApproved':False};dst.with_suffix('.audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
