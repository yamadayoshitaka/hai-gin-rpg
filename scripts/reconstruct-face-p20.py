"""P20 independent four-view projection reconstruction (review geometry only).
Usage: python scripts/reconstruct-face-p20.py P19_four_view_reference_master.zip OUTPUT
Dependencies: numpy scipy scikit-image opencv-python pillow trimesh.
Generated color projection is not a rig, facial feature segmentation or PBR skin.
"""
import os,io,zipfile,json,sys
import numpy as np,cv2,trimesh
from PIL import Image
from scipy.ndimage import gaussian_filter,map_coordinates,binary_fill_holes
from skimage.measure import marching_cubes
if len(sys.argv)!=3: raise SystemExit(__doc__)
Z=zipfile.ZipFile(sys.argv[1]); OUT=sys.argv[2];os.makedirs(OUT,exist_ok=True)
N=256;VIEWS=['front','right','back','oblique'];IDS=['commander-male','garan','shion']
def load(id,v):
 im=np.asarray(Image.open(io.BytesIO(Z.read(f'{id}/{v}.png'))).convert('RGB').resize((N,N),Image.Resampling.LANCZOS));hsv=cv2.cvtColor(im,cv2.COLOR_RGB2HSV);val=hsv[:,:,2];sat=hsv[:,:,1];mask=((val<220)|((sat>24)&(val<249))).astype('uint8');n,lab,stats,_=cv2.connectedComponentsWithStats(mask,8);mask=lab==(1+np.argmax(stats[1:,4]));return im,binary_fill_holes(mask)
def sdf(mask):
 return cv2.distanceTransform(mask.astype('uint8'),cv2.DIST_L2,5)-cv2.distanceTransform((~mask).astype('uint8'),cv2.DIST_L2,5)
def bounds(mask):
 a=[]
 for y in range(N):
  r=np.flatnonzero(mask[y]);a.append((r[0],r[-1]) if len(r) else (np.nan,np.nan))
 a=np.array(a);ok=np.isfinite(a[:,0])
 for j in range(2):a[:,j]=np.interp(np.arange(N),np.flatnonzero(ok),a[ok,j])
 return a,ok
def create(id):
 ims,ms=zip(*[load(id,v) for v in VIEWS]);ds=[sdf(m) for m in ms];bs=[bounds(m)[0] for m in ms]
 step=1.65;x=np.arange(-93,94,step);y=np.arange(4,255,step);z=np.arange(-130,62,step)
 X,Y,Zz=np.meshgrid(x,y,z,indexing='ij',sparse=True);shape=(len(x),len(y),len(z))
 coords=lambda u:(np.broadcast_to(Y,shape),np.broadcast_to(u,shape))
 sample=lambda a,u:map_coordinates(a,coords(u),order=1,mode='constant',cval=-100).astype(np.float32)
 FL=np.interp(y,np.arange(N),bs[0][:,0])-128;FR=np.interp(y,np.arange(N),bs[0][:,1])-128
 BL=128-np.interp(y,np.arange(N),bs[2][:,1]);BR=128-np.interp(y,np.arange(N),bs[2][:,0])
 L=.65*FL+.35*BL;R=.65*FR+.35*BR;ZL=np.interp(y,np.arange(N),bs[1][:,0])-128;ZR=np.interp(y,np.arange(N),bs[1][:,1])-128
 cx=(L+R)/2;rx=np.maximum((R-L)/2,1);cz=(ZL+ZR)/2;rz=np.maximum((ZR-ZL)/2,1)
 A=(X-cx[None,:,None])/rx[None,:,None];B=(Zz-cz[None,:,None])/rz[None,:,None]
 exponent=np.where((y>135)&(y<207),2.65,2.15)[None,:,None]
 section=(1-(np.abs(A)**exponent+np.abs(B)**exponent)**(1/exponent))*np.minimum(rx,rz)[None,:,None]
 f=sample(ds[0],X+128);b=sample(ds[2],128-X);s=sample(ds[1],Zz+128);ob=sample(ds[3],128+(X+Zz)*.70710678)
 field=np.minimum.reduce([section.astype('float32'),f+1.2,b+2.5,s+1.2,ob+5.5])
 rgb=ims[0].astype(np.float32);sat=rgb.max(2)-rgb.min(2);skin=(sat>25)&(rgb[:,:,0]>rgb[:,:,2]+18)&ms[0];gray=cv2.cvtColor(ims[0],cv2.COLOR_RGB2GRAY).astype(np.float32)
 lum=gaussian_filter(gray,1.8)-gaussian_filter(gray,8);relief=np.clip(lum*.045,-2.5,2.5)*gaussian_filter(skin.astype(float),2)
 r=map_coordinates(relief,coords(X+128),order=1,mode='constant',cval=0)
 field+=r*np.clip((B-.35)/.65,0,1)*np.clip(np.abs(A)*2,0,1)
 field=gaussian_filter(field,.95);field[:,0,:]=-2;field[:,-1,:]=-2;field[0,:,:]=-2;field[-1,:,:]=-2;field[:,:,0]=-2;field[:,:,-1]=-2
 vv,ff,_,_=marching_cubes(field,0,spacing=(step,step,step),allow_degenerate=False);vv+=np.array([x[0],y[0],z[0]])
 world=np.column_stack([vv[:,0],128-vv[:,1],vv[:,2]])*.00133;mesh=trimesh.Trimesh(vertices=world,faces=ff[:,::-1],process=False);trimesh.repair.fix_normals(mesh)
 normals=mesh.vertex_normals;uvs=[(vv[:,0]+128,vv[:,1]),(vv[:,2]+128,vv[:,1]),(128-vv[:,0],vv[:,1]),(128+(vv[:,0]+vv[:,2])*.70710678,vv[:,1])]
 dirs=np.array([[0,0,1],[-1,0,0],[0,0,-1],[-.70710678,0,.70710678]])
 colors=[];weights=[]
 for i,(u,v) in enumerate(uvs):
  col=np.stack([map_coordinates(ims[i][:,:,k],(v,u),order=1,mode='nearest') for k in range(3)],axis=1).astype(float)
  d=map_coordinates(ds[i],(v,u),order=1,mode='constant',cval=-100)
  dot=np.abs(normals@dirs[i])*.9 if i==1 else np.maximum(normals@dirs[i],0)
  w=(dot**8+.00001)*np.clip((d+1)/5,.01,1);colors.append(col);weights.append(w)
 weights=np.array(weights).T;colors=np.stack(colors,axis=1);weights/=np.maximum(weights.sum(1,keepdims=True),1e-8);c=(colors*weights[:,:,None]).sum(1)
 mesh.visual.vertex_colors=np.c_[np.clip(c,0,255).astype('uint8'),np.full(len(c),255,dtype='uint8')]
 mesh.export(f'{OUT}/{id}_P20_projection_prototype.glb')
 metrics={};allrows={}
 for i,(u,v) in enumerate(uvs):
  canvas=np.zeros((N,N),np.uint8);pts=np.round(np.c_[u,v]).astype('int32')
  for tri in ff:cv2.fillConvexPoly(canvas,pts[tri],1)
  pred=canvas.astype(bool);tar=ms[i];intersection=int((pred&tar).sum());union=int((pred|tar).sum());metrics[VIEWS[i]]={'iou':round(intersection/max(1,union),4),'missing':int((tar&~pred).sum()),'extra':int((pred&~tar).sum())}
  allrows[VIEWS[i]]=[[int(t[0]),int(t[1])] if valid else None for t,valid in zip(*bounds(tar))]
  overlay=ims[i].copy();overlay[pred&~tar]=[30,160,240];overlay[tar&~pred]=[235,85,60];cv2.imwrite(f'{OUT}/{id}_{VIEWS[i]}_overlay.png',cv2.cvtColor(overlay,cv2.COLOR_RGB2BGR))
 return {'vertices':len(world),'triangles':len(ff),'watertight':bool(mesh.is_watertight),'metrics':metrics,'dense_rows':allrows}
report={id:create(id) for id in IDS}
json.dump(report,open(OUT+'/audit.json','w'),ensure_ascii=False,indent=2)
print(json.dumps({k:{a:b for a,b in v.items() if a!='dense_rows'} for k,v in report.items()},indent=2))
