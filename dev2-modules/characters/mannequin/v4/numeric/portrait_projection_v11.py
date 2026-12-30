"""Reference-independent actual GLB front projection and reusable 2D diagnostic.
The source portrait only supplies 2D marks and visible polygons; no photo vertices
or depth are used. The fixed camera matches render_anatomical_review_v10.py.
"""
import ctypes, hashlib, io, json, subprocess, tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import binary_closing,binary_fill_holes,binary_opening,label,median_filter
from scipy.spatial.transform import Rotation
from audit_anatomy_glb_v4 import glb,read
from local_mannequin_v5 import Model,effective
from material_depth_v10 import iris_geometry
from scipy.ndimage import map_coordinates

def init_library():
    src=Path(__file__).with_name('portrait_raster_v11.cpp')
    out=Path(tempfile.gettempdir())/('sr_portrait_raster_'+hashlib.sha256(src.read_bytes()).hexdigest()[:16]+'.so')
    if not out.exists():
        tmp=out.with_suffix('.tmp.so')
        subprocess.run(['g++','-O3','-shared','-fPIC',str(src),'-o',str(tmp)],check=True)
        tmp.replace(out)
    lib=ctypes.CDLL(str(out));f=lib.raster
    f.argtypes=[ctypes.c_void_p,ctypes.c_void_p,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_int,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_bool]
    f.restype=None
    return lib
LIB=init_library()
def world_transforms(d):
    nodes=d['nodes'];parent={j:i for i,n in enumerate(nodes) for j in n.get('children',[])}
    cache={}
    def world(i):
        if i in cache:return cache[i]
        n=nodes[i];m=np.eye(4)
        if 'matrix' in n:m=np.array(n['matrix']).reshape(4,4).T
        else:
            m[:3,:3]=Rotation.from_quat(n.get('rotation',[0,0,0,1])).as_matrix()@np.diag(n.get('scale',[1,1,1]))
            m[:3,3]=n.get('translation',[0,0,0])
        cache[i]=world(parent[i])@m if i in parent else m
        return cache[i]
    return {n['name']:world(i) for i,n in enumerate(nodes)}
class Projector:
    def __init__(self,source,size=768):
        self.m=Model(source);self.old={n:effective(self.m,n) for n in self.m.mesh}
        self.t={n:np.ascontiguousarray(t,np.int32) for n,t in self.m.t.items()}
        self.names=list(self.old);self.id={n:i+1 for i,n in enumerate(self.names)}
        worlds=world_transforms(self.m.d);left,right=(worlds['eye.'+s][:3,3] for s in ('L','R'))
        self.ipd=float(np.linalg.norm(left-right));self.center=(left+right)/2;self.center[1]-=.09*self.ipd
        self.size=size;self.scale=size/(self.ipd*4.64)
        n='Eyeball_L';m=self.m.mesh[n];pr=m['primitives'][0];self.texture_uv={}
        for side in ('L','R'):
            n='Eyeball_'+side;pr=self.m.mesh[n]['primitives'][0]
            self.texture_uv[n]=read(self.m.d,self.m.b,pr['attributes']['TEXCOORD_0'])
        eye=self.m.d['materials'][pr['material']];idx=self.m.d['textures'][eye['pbrMetallicRoughness']['baseColorTexture']['index']]['source'];view=self.m.d['bufferViews'][self.m.d['images'][idx]['bufferView']]
        self.atlas=np.array(Image.open(io.BytesIO(self.m.b[view.get('byteOffset',0):view.get('byteOffset',0)+view['byteLength']])).convert('RGB'))
        self.iris=iris_geometry(self.atlas)
    def project(self,v):
        q=np.asarray(v,float).copy();q[:,0]=(q[:,0]-self.center[0])*self.scale+self.size/2
        q[:,1]=(self.center[1]-q[:,1])*self.scale+self.size/2
        return np.ascontiguousarray(q)
    def raster(self,verts=None,select=None):
        v=self.old if verts is None else verts;N=self.size
        depth=np.full((N,N),-np.inf);ids=np.zeros((N,N),np.int32);tri=np.full((N,N),-1,np.int32);uv=np.zeros((N,N,2),np.float32)
        for n in self.names:
            if select is not None and n not in select:continue
            a=self.project(v[n]);t=self.t[n]
            LIB.raster(a.ctypes.data,t.ctypes.data,len(t),N,N,self.id[n],depth.ctypes.data,ids.ctypes.data,tri.ctypes.data,uv.ctypes.data,False)
        return ids,tri,uv
    def bind(self,xy,mesh,buf=None,max_distance=10):
        if buf is None:buf=self.raster(select=[mesh])
        ids,tri,uv=buf; q=np.asarray(xy,float);x,y=np.floor(q).astype(int)
        N=self.size;X0=max(0,x-max_distance);X1=min(N,x+max_distance+1);Y0=max(0,y-max_distance);Y1=min(N,y+max_distance+1)
        ys,xs=np.nonzero(ids[Y0:Y1,X0:X1]==self.id[mesh]);xs+=X0;ys+=Y0
        if len(xs)==0:raise ValueError(f'No visible {mesh} near {xy}')
        j=np.argmin((xs+.5-q[0])**2+(ys+.5-q[1])**2);x,y=int(xs[j]),int(ys[j]);t=self.t[mesh][tri[y,x]]
        a,b=uv[y,x];weights=np.array([1-a-b,a,b])
        point=weights@self.old[mesh][t]
        base=self.project(point[None])[0,:2]
        return mesh,t,weights,q-base
    def tracked(self,binds,verts):
        return np.array([self.project((weights@verts[n][t])[None])[0,:2]+off for n,t,weights,off in binds])
    def eye_mask(self,buf,s):
        ids=buf[0];m=ids==self.id['Eyeball_'+s]
        return binary_fill_holes(binary_closing(m,iterations=1))
    def pupil_mask(self,buf,s):
        ids,ti,w=buf;n='Eyeball_'+s;m=ids==self.id[n];r,c=np.where(m)
        out=np.zeros_like(m)
        if not len(r):return out
        tri=self.t[n][ti[r,c]];weights=w[r,c];bary=np.c_[1-weights.sum(1),weights]
        uv=(self.texture_uv[n][tri]*bary[:,:,None]).sum(1)
        H,W=self.atlas.shape[:2]
        uvpix=uv*np.array([W-1,H-1])
        # Determine the closest atlas iris island; the texture centers are geometry of embedded atlas, not source-image.
        rr=np.full(len(r),np.inf)
        for cx,cy,rx,ry in self.iris.values():rr=np.minimum(rr,np.hypot((uvpix[:,0]-cx)/rx,(uvpix[:,1]-cy)/ry))
        rgb=np.stack([map_coordinates(self.atlas[...,j].astype(float),[uvpix[:,1],uvpix[:,0]],order=1,mode='nearest') for j in range(3)],1)
        out[r,c]=(rr<.60)&(rgb.mean(1)<36)
        return binary_fill_holes(binary_closing(out,iterations=1))
    def iris_mask(self,buf,s):
        ids,ti,w=buf;n='Eyeball_'+s;r,c=np.where(ids==self.id[n]);out=np.zeros_like(ids,dtype=bool)
        tri=self.t[n][ti[r,c]];weights=w[r,c];bary=np.c_[1-weights.sum(1),weights]
        uv=(self.texture_uv[n][tri]*bary[:,:,None]).sum(1);H,W=self.atlas.shape[:2];uvpix=uv*np.array([W-1,H-1]);rr=np.full(len(r),np.inf)
        for cx,cy,rx,ry in self.iris.values():rr=np.minimum(rr,np.hypot((uvpix[:,0]-cx)/rx,(uvpix[:,1]-cy)/ry))
        out[r,c]=rr<=1
        return binary_fill_holes(binary_closing(out,iterations=1))
    def brow_mask(self,buf,s):
        ids=buf[0];m=ids==self.id['Eyebrow_'+s]
        # envelope closes gaps between physical fibers; not individual brow hair coverage
        return binary_fill_holes(binary_closing(m,iterations=3))
    def forehead_mask(self,buf,roi):
        ids=buf[0];m=(ids==self.id['ContinuousBody'])&roi
        m=binary_fill_holes(binary_closing(m,iterations=3))&roi
        lab,count=label(m)
        if count:
            counts=np.bincount(lab.ravel());counts[0]=0;m=lab==counts.argmax()
        return m

def polygon(size,pts):
    im=Image.new('1',(size,size));ImageDraw.Draw(im).polygon([tuple(p) for p in pts],fill=1);return np.asarray(im).copy()
def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
def mask_stats(m):
    y,x=np.where(m)
    if len(x)<5:return None
    pts=np.c_[x+.5,y+.5];c=pts.mean(0);q=pts-c;cov=q.T@q/len(pts)
    e,u=np.linalg.eigh(cov);v=u[:,1];angle=np.arctan2(v[1],v[0]);angle=(angle+np.pi/2)%np.pi-np.pi/2
    return np.array([c[0],c[1],np.sqrt(e[1])*4,np.sqrt(e[0])*4,angle*20])
