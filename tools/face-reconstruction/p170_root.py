"""P170 height-preserving radial root taper, screened against frozen reference."""
from p169_eye_root import *
from scipy.sparse import coo_matrix
sc=base;v,f,c,d=sc['hair_fused'];h=sc['head_neck'][0];tree=cKDTree(h);dist,idx=tree.query(v);nn=normals(v,f);under=np.zeros(len(v),bool)
for a in (0,35,-35):
 ids,tri=lower(sc,a,-40);under[f[tri[(ids==list(sc).index('hair_fused'))&(tri>=0)]].ravel()]=True
ctr=np.array([0.,-.020]);xz=v[:,[0,2]]-ctr;rho=np.linalg.norm(xz,axis=1);direction=xz/np.maximum(rho[:,None],1e-9);hxz=h[:,[0,2]]-ctr;hr=np.linalg.norm(hxz,axis=1);hd=hxz/np.maximum(hr[:,None],1e-9)
T=cKDTree(np.c_[hd*.072,h[:,1]]);ds,jj=T.query(np.c_[direction*.072,v[:,1]],k=8);ww=np.exp(-(ds/.004)**2);rad=(hr[jj]*ww).sum(1)/np.maximum(ww.sum(1),1e-12);rad=np.where(ww.sum(1)>1e-8,rad,rho);gap=np.maximum(rho-rad-.0008,0);delta=np.zeros_like(v);delta[:,[0,2]]=-direction*gap[:,None];delta[:,0]*=.15
seed=under&(nn[:,1]<-.45)&(v[:,1]>.095)&(dist>.002)
assert seed.any()
near=cKDTree(v[seed]).query(v)[0];w=np.exp(-(near/.004)**2)*np.clip((-nn[:,1]+.15)/.8,0,1)*np.clip((v[:,1]-.085)/.025,0,1)*np.clip((dist-.001)/.004,0,1)
rows=np.concatenate([f[:,0],f[:,1],f[:,2],f[:,1],f[:,2],f[:,0]]);cols=np.concatenate([f[:,1],f[:,2],f[:,0],f[:,0],f[:,1],f[:,2]])
A=coo_matrix((np.ones(len(rows)),(rows,cols)),shape=(len(v),len(v))).tocsr();A.data[:]=1;A=A.multiply(1/np.maximum(np.asarray(A.sum(1)),1)).tocsr()
dv=delta*w[:,None];original=dv.copy();p,ff,fc,fd=sc['hair_swept_fibers'];dd,ii=cKDTree(v).query(p);bm,_=evaluate(base);cl=closed(base);logs=[];best=(float(dist[seed].mean()),sc,None)
for iteration in range(24):
 dv=.9*(A@dv)+.1*original
 if iteration not in (5,11,23):continue
 for k in (.75,1):
  q=(v+dv*k).astype('f4');trial=dict(sc);trial['hair_fused']=(q,f,c,d);trial['hair_swept_fibers']=((p+dv[ii]*k*np.exp(-(dd/.003)**2)[:,None]).astype('f4'),ff,fc,fd)
  m,_=evaluate(trial);g=tree.query(q)[0][seed].mean();worst=min(m[x]['hair']-bm[x]['hair'] for x in m)
  ok=all(m[x]['holes']<=bm[x]['holes'] for x in m) and worst>=-.002 and closed(trial)==cl and min(eyes(trial))>=.95
  logs.append({'iterations':iteration+1,'strength':k,'gapMM':float(g*1000),'worstHairIoUChange':worst,'passed':bool(ok)})
  if ok and g<best[0]:best=(g,trial,[iteration+1,k])
out=Path(sys.argv[2]).resolve();export(best[1],out);actual=load(out);assert closed(actual)==cl and min(eyes(actual))>=.95
report={'baselineGapMM':float(dist[seed].mean()*1000),'finalGapMM':float(best[0]*1000),'selected':best[2],'candidates':logs,'eyeIoU':eyes(actual),'closure':cl,'releaseApproved':False}
out.with_suffix('.root.json').write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
