"""Read-only V12 diagnostic: fixed-camera part projection with new jaw metrics.
Manual source contours and iris/pupil ellipses are observations, not truth about 3D.
Barycentric skin landmarks are bound on the audited V10 source and carried
through the same topology; no new portrait optimizer is called.
"""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from portrait_projection_v11 import Projector,polygon,iou,mask_stats
from portrait_fit_v11 import ellipse,rows,fixed_rows,meanerr
REGIONS=('eye_R','eye_L','brow_L','lips','forehead')
def band(n,xy,width):
    im=Image.new('1',(n,n));ImageDraw.Draw(im).line([tuple(z) for z in xy],fill=1,width=width)
    return np.array(im)
class Measure:
    def __init__(self,source,anchor_source,target):
        self.p=Projector(source);self.anchor=Projector(anchor_source,self.p.size)
        self.input=json.loads(Path(target).read_text());self.N=self.p.size
        A=np.array(self.input['baseline_alignment']['matrix']);T=np.array(self.input['baseline_alignment']['translation']);inv=np.linalg.inv(A)
        self.map=lambda p:(np.asarray(p)-T)@inv.T
        self.ref={k:self.map(v) for k,v in self.input['reference_points'].items()}
        self.IPD=float(np.linalg.norm(self.ref['anchors'][0]-self.ref['anchors'][1]))
        self.visible={}
        for side,key,label in [('R','left_eye','left'),('L','right_eye','right')]:
            a=polygon(self.N,self.ref[key]);self.visible['eye_'+side]=a
            for tag in ('iris','pupil'):
                x,y,rx,ry=self.input['visible_'+tag+'_ellipses'][label];c=self.map([[x,y]])[0];s=np.linalg.norm(inv[:,0])
                self.visible[tag+'_'+side]=ellipse(self.N,[c[0],c[1],rx*s,ry*s])&a
        self.visible['brow_L']=polygon(self.N,self.ref['right_brow'])
        self.visible['lips']=polygon(self.N,self.ref['lips'])
        self.roi=polygon(self.N,self.map([[250,140],[590,140],[590,260],[250,260]]))
        self.visible['forehead']=polygon(self.N,self.ref['forehead'])&self.roi
        self.hair_rows=np.linspace(self.map([[400,145]])[0,1],self.map([[400,255]])[0,1],7).astype(int)
        self.visible['jaw']=polygon(self.N,self.ref['chin'])
        self.visible['jaw_band']=band(self.N,self.ref['chin'],max(3,round(self.IPD*.04)))
        body=self.anchor.raster(select=['ContinuousBody'])
        self.bindings={k:[self.anchor.bind(x,'ContinuousBody',body,max_distance=16) for x in self.input['manual_baseline_points'][k]] for k in ('lips','nose','mouth_seam','chin')}
    def evaluate(self,verts=None,projector=None):
        p=self.p if projector is None else projector
        v=p.old if verts is None else verts
        buf=p.raster(v);m={}
        for s in ('L','R'):
            m['eye_'+s]=p.eye_mask(buf,s);m['iris_'+s]=p.iris_mask(buf,s);m['pupil_'+s]=p.pupil_mask(buf,s)
        m['brow_L']=p.brow_mask(buf,'L');m['forehead']=p.forehead_mask(buf,self.roi)
        tracks={k:p.tracked(b,v) for k,b in self.bindings.items()}
        m['lips']=polygon(self.N,tracks['lips']);m['jaw']=polygon(self.N,tracks['chin'])
        m['jaw_band']=band(self.N,tracks['chin'],max(3,round(self.IPD*.04)))
        s={k:iou(m[k],a) for k,a in self.visible.items()}
        er={k:np.linalg.norm(q-self.ref[k],axis=1)/self.IPD for k,q in tracks.items()}
        return {'masks':m,'tracks':tracks,'metrics':{
          'region_iou':s,'v11_five_region_mean_iou':float(np.mean([s[k] for k in REGIONS])),
          'six_region_mean_iou':float(np.mean([s[k] for k in (*REGIONS,'jaw')])),
          'nose_landmark_agreement':max(0.,1.-float(er['nose'].mean())),
          'nose_worst_point_error_ipd':float(er['nose'].max()),
          'jaw_point_agreement':max(0.,1.-float(er['chin'].mean())),
          'jaw_worst_point_error_ipd':float(er['chin'].max()),
          'mouth_seam_mean_error_ipd':float(er['mouth_seam'].mean()),
          'scope':'five-region same method as V11; jaw closed lower-face region and near-boundary band IoU; nose only visible point proxy, no true depth/surface similarity; manually annotated target'} }
    def features(self,masks,tracks):
        a=[]
        def add(v,w):
            v=np.asarray(v,float);a.extend(v.ravel()*w/np.sqrt(v.size))
        for s in ('L','R'):
            add(rows(masks['eye_'+s]),1.7)
            for k in ('pupil','iris'):
                v=mask_stats(masks[k+'_'+s]);add(v[:4] if v is not None else [-100,-100,0,0],1.0 if k=='pupil' else .65)
        add(rows(masks['brow_L']),1.1)
        add(fixed_rows(masks['forehead'],self.hair_rows),1.4)
        add(tracks['lips'],1.05);add(tracks['mouth_seam'],.55);add(tracks['nose'],1.1);add(tracks['chin'],1.8)
        return np.array(a)
    def residual(self,result):return self.features(result['masks'],result['tracks'])-self.features(self.visible,self.ref)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('anchor_source');p.add_argument('target');p.add_argument('output');a=p.parse_args()
    m=Measure(a.source,a.anchor_source,a.target);r=m.evaluate()
    Path(a.output).write_text(json.dumps(r['metrics'],indent=2));print(json.dumps(r['metrics']))
