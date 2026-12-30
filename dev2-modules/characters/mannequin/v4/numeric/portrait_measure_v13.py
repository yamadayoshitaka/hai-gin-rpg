"""High-density fixed-camera reference measurement, no geometry inference.
Input dense image-derived segmentation; 1536 raster, same V11 projection
coordinate system; independent visible and hair-hidden eye masks.
"""
import json
from pathlib import Path
import numpy as np
from scipy.ndimage import binary_closing,binary_fill_holes,binary_erosion,distance_transform_edt,label
from portrait_projection_v11 import Projector,LIB,polygon,iou
from PIL import Image,ImageDraw

KEYS=('eye_R','eye_L','iris_R','iris_L','pupil_R','pupil_L','forehead')
class CropProjector(Projector):
    def __init__(self,source,crop,full=1536):
        super().__init__(source,full)
        self.x0,self.y0,self.n=map(int,crop)
        self._proj_cache={}
    def raster(self,verts=None,select=None):
        N=self.n
        depth=np.full((N,N),-np.inf);ids=np.zeros((N,N),np.int32);tri=np.full((N,N),-1,np.int32);uv=np.zeros((N,N,2),np.float32)
        v=self.old if verts is None else verts
        for n in self.names:
            if select is not None and n not in select:continue
            x=v[n]
            if x is self.old[n] and n in self._proj_cache:a=self._proj_cache[n]
            else:
                a=self.project(x);a[:,0]-=self.x0;a[:,1]-=self.y0
                if x is self.old[n]:self._proj_cache[n]=a
            if np.max(a[:,0])<0 or np.min(a[:,0])>=N or np.max(a[:,1])<0 or np.min(a[:,1])>=N:continue
            t=self.t[n]
            LIB.raster(a.ctypes.data,t.ctypes.data,len(t),N,N,self.id[n],depth.ctypes.data,ids.ctypes.data,tri.ctypes.data,uv.ctypes.data,False)
        return ids,tri,uv
    def eye_mask(self,buf,s):
        m=buf[0]==self.id['Eyeball_'+s]
        return binary_fill_holes(binary_closing(m,iterations=2))
    def forehead_mask(self,buf,roi):
        m=(buf[0]==self.id['ContinuousBody'])&roi
        m=binary_fill_holes(binary_closing(m,iterations=3))&roi
        lab,count=label(m)
        if count:
            counts=np.bincount(lab.ravel());counts[0]=0;m=lab==counts.argmax()
        return m

def bounds(m):
    y,x=np.nonzero(m)
    if not len(x):return None
    return np.array([x.min()+.5,y.min()+.5,x.max()+.5,y.max()+.5])
def col_sample(mask,count=64):
    """At each normalized horizontal aperture section measure upper/lower edge,
    plus absolute tips. No interpolation of only a coarse original trace;
    dense curves produced from actual raster mask at native-scale resolution.
    """
    yy,xx=np.nonzero(mask)
    if not len(xx):raise ValueError('Empty projected anatomical part')
    lo=int(xx.min());hi=int(xx.max());a=np.full(hi-lo+1,np.inf);b=np.full(hi-lo+1,-np.inf)
    np.minimum.at(a,xx-lo,yy+.5);np.maximum.at(b,xx-lo,yy+.5)
    valid=np.isfinite(a);u=np.arange(len(a));q=np.linspace(0,len(a)-1,count)
    top=np.interp(q,u[valid],a[valid]);bottom=np.interp(q,u[valid],b[valid])
    return np.r_[ [lo+.5,hi+.5,(top[0]+bottom[0])*.5,(top[-1]+bottom[-1])*.5], top/np.sqrt(count),bottom/np.sqrt(count)]
def row_sample(mask,rows):
    yy,xx=np.nonzero(mask)
    if not len(xx):raise ValueError('Empty forehead projection')
    h=mask.shape[0];a=np.full(h,np.inf);b=np.full(h,-np.inf)
    np.minimum.at(a,yy,xx+.5);np.maximum.at(b,yy,xx+.5)
    valid=np.isfinite(a);u=np.arange(h)
    l=np.interp(rows,u[valid],a[valid]);r=np.interp(rows,u[valid],b[valid])
    return np.r_[l/np.sqrt(len(rows)),r/np.sqrt(len(rows))]
def boundary_stats(ref,pred,px_scale):
    a=ref&~binary_erosion(ref);b=pred&~binary_erosion(pred)
    if not a.any() or not b.any():return {'mean_symmetric_edge_error_source_px':None,'boundary_within_2px':0.}
    da=distance_transform_edt(~a);db=distance_transform_edt(~b)
    d=np.r_[da[b],db[a]]*px_scale
    return {'mean_symmetric_edge_error_source_px':float(d.mean()),'boundary_within_2px':float(np.mean(d<=2.))}
class DenseMeasure:
    def __init__(self,source,target,crop=None):
        self.target=json.loads(Path(target).read_text())
        self.parts=self.target['parts']
        self.A=np.array(self.target['baseline_alignment']['matrix']);self.T=np.array(self.target['baseline_alignment']['translation'])
        self.inv=np.linalg.inv(self.A)
        self.raw_to_full=lambda p:2*(np.asarray(p)-self.T)@self.inv.T
        self.raw_poly={k:np.asarray(self.parts[k]['polygon'],float) for k in KEYS}
        # Fixed observed forehead ROI: raw image [250,590] horizontally and actual
        # dense forehead target vertical limits. No candidate-dependent crop.
        f=self.raw_poly['forehead']; ymin=float(f[:,1].min());ymax=float(f[:,1].max())
        self.raw_roi=np.array([[250,ymin],[590,ymin],[590,ymax],[250,ymax]])
        if crop is None:
            p=self.raw_to_full(np.vstack([*self.raw_poly.values(),self.raw_roi]));mn=np.floor(p.min(0)-70).astype(int);mx=np.ceil(p.max(0)+70).astype(int)
            n=int(max(mx-mn));crop=(int(mn[0]),int(mn[1]),n)
        self.crop=tuple(crop);self.origin=np.array(self.crop[:2]);self.p=CropProjector(source,self.crop);N=self.crop[2]
        self.map=lambda p:self.raw_to_full(p)-self.origin
        self.ref={k:polygon(N,self.map(v)) for k,v in self.raw_poly.items()}
        self.roi=polygon(N,self.map(self.raw_roi))
        self.ref['forehead']&=self.roi
        for s in 'LR':
            # Target iris and pupil explicitly visible through annotated aperture.
            self.ref['iris_'+s]&=self.ref['eye_'+s];self.ref['pupil_'+s]&=self.ref['eye_'+s]
        y,x=np.nonzero(self.ref['forehead']);self.hrows=np.linspace(y.min()+1,y.max()-1,120)
        self.raw_px_per_raster=float(np.linalg.norm(self.A[:,0])/2)
        self.native_px_per_raster=self.raw_px_per_raster*1536/750
        self.nhair_names=[n for n in self.p.names if not n.startswith('Hair_')]
        self.ref_features={s:self.features(self.ref,s) for s in ('L','R','hair')}
    def features(self,masks,g):
        if g=='hair':return row_sample(masks['forehead'],self.hrows)
        out=[]
        for k,w in (('eye_',1.),('iris_',.78),('pupil_',1.0)):
            try:v=col_sample(masks[k+g],64)
            except ValueError:v=np.ones(132)*-100
            # center/extent plus 128 dense contour samples per local part
            out.append(v*w)
        return np.concatenate(out)
    def masks(self,verts=None,kind='all',hair_hidden=False,projector=None):
        p=self.p if projector is None else projector
        names=self.nhair_names if hair_hidden else None
        if kind in ('L','R') and hair_hidden:
            names=[n for n in self.nhair_names if n=='ContinuousBody' or n in ('Eyeball_'+kind,'Eyelash_'+kind) or n.startswith('Eyelash') or n.startswith('Lash')]
        buf=p.raster(verts,select=names);out={}
        if kind in ('all','hair'):
            out['forehead']=p.forehead_mask(buf,self.roi)
        for s in ('L','R'):
            if kind not in ('all',s):continue
            out['eye_'+s]=p.eye_mask(buf,s)
            out['iris_'+s]=p.iris_mask(buf,s)&out['eye_'+s]
            out['pupil_'+s]=p.pupil_mask(buf,s)&out['eye_'+s]
        return out
    def scores(self,masks):
        return {k:iou(self.ref[k],masks[k]) for k in masks}
    def measure(self,verts=None,projector=None,detail=False):
        visible=self.masks(verts,projector=projector);hidden=self.masks(verts,hair_hidden=True,projector=projector)
        v=self.scores(visible);h={k:x for k,x in self.scores(hidden).items() if k!='forehead'}
        a={'visible_iou':v,'hair_hidden_eye_iou':h,'target_sample_count':{k:len(p) for k,p in self.raw_poly.items()},
           'target_scope':'visible reference; hidden roots/depth not measured; iris and pupil clipped to visible aperture',
           'eye_mean':{s:float(np.mean([v[k+s] for k in ('eye_','iris_','pupil_')])) for s in 'LR'},
           'all_7_mean':float(np.mean(list(v.values())))}
        if detail:a['boundary']= {k:boundary_stats(self.ref[k],visible[k],self.native_px_per_raster) for k in KEYS}
        return a
    def part_eval(self,verts,g,hidden=False):
        masks=self.masks(verts,g,hair_hidden=hidden);score=self.scores(masks)
        try:feat=self.features(masks,g)
        except ValueError:feat=np.ones_like(self.ref_features[g])*-100
        res=feat-self.ref_features[g]
        return score,feat,res
if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('target');p.add_argument('out')
    a=p.parse_args();m=DenseMeasure(a.source,a.target);r=m.measure(detail=True);Path(a.out).write_text(json.dumps(r,indent=2));print(json.dumps(r,indent=2))
