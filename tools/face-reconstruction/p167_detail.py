from p167_metrics import *
from scipy.ndimage import gaussian_filter1d
side=np.array(parts['side']['ear'][0],float)
outline=np.column_stack([(331-side[:,1])/1.5,(side[:,0]-238)/1.5]);center=outline.mean(0)
def ray_boundary(origin,direction,polygon):
 vals=[]
 for a,b in zip(polygon,np.roll(polygon,-1,axis=0)):
  A=np.column_stack([direction,-(b-a)])
  if abs(np.linalg.det(A))<1e-9:continue
  t,u=np.linalg.solve(A,a-origin)
  if t>0 and 0<=u<=1:vals.append(t)
 return min(vals) if vals else 0.
def reconstruct(name,alpha,dx,dy,dz,relief):
 v,f,c,d=base[name];old=v.reshape(28,97,3)*1000;sign=-1 if name=='ear_L' else 1
 origin=old[0,:,:].mean(0)[1:];theta=old[-1,:,1:]-origin;theta/=np.linalg.norm(theta,axis=1,keepdims=True)
 edge=np.array([center+t*ray_boundary(center,t,outline) for t in theta]);r=np.linspace(.01,1,28)[:,None,None];yz=center[None,None,:]+r*(edge-center)[None,:,:];yz[:,:,0]+=dy;yz[:,:,1]+=dz
 q=old.copy();q[:,:,1:]=(1-alpha)*old[:,:,1:]+alpha*yz
 rr=r[:,:,0];q[:,:,0]+=sign*(dx+relief*(np.exp(-((rr-.84)/.12)**2)-.65*np.exp(-((rr-.45)/.20)**2))*(1-rr**8))
 return (q.reshape(-1,3)/1000).astype('f4')
def remodel_lid(name,alpha,dxscale,zlift):
 v,f,c,d=base[name];tag=name.split('_')[1];upper=name.endswith('upper');old=v.reshape(12,-1,3)*1000;rim=old[-1].copy();outer=old[0];points=np.array(parts['front']['eye'][0 if tag=='L' else 1]);target=poly((432,432),[tuple(map(int,p)) for p in points]);xs=np.where(target.any(0))[0];lo,hi=xs.min(),xs.max();xx=220+1.5*rim[:,0];frac=(xx-xx.min())/max(1e-6,np.ptp(xx));tx=(lo+.6)+(hi-lo-1.2)*frac;tx=xx+(tx-xx)*dxscale
 bounds=np.array([(np.where(target[:,i])[0].min() if upper else np.where(target[:,i])[0].max()) for i in xs],float)
 bounds=gaussian_filter1d(bounds,1.5,mode='nearest');ty=np.interp(tx,xs,bounds);ty+=-.35 if upper else .35
 new=rim.copy();new[:,0]+=((tx-220)/1.5-rim[:,0])*alpha;new[:,1]+=((327-ty)/1.5-rim[:,1])*alpha
 ev=base['eye_'+tag][0]*1000;ec=(ev.min(0)+ev.max(0))/2;rad=(ev.max(0)-ev.min(0))/2
 def globe(x,y):return ec[2]+rad[2]*np.sqrt(np.maximum(.005,1-((x-ec[0])/rad[0])**2-((y-ec[1])/rad[1])**2))
 new[:,2]=rim[:,2]+globe(new[:,0],new[:,1])-globe(rim[:,0],rim[:,1])+zlift*alpha
 q=np.linspace(0,1,12)[:,None,None];changed=old+(new-rim)[None,:,:]*q**1.25;changed[0]=outer;changed[:,0]=old[:,0];changed[:,-1]=old[:,-1]
 p=(changed.reshape(-1,3)/1000).astype('f4');dd={k:(v+dv-p).astype('f4') if k=='blink' else dv.copy() for k,dv in d.items()};return p,f,c,dd
