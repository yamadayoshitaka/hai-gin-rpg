"""V13 estimator with image-specific, immutable registration and ROI."""
import json
from pathlib import Path
import numpy as np
from portrait_measure_v13 import DenseMeasure,CropProjector,KEYS
from portrait_projection_v11 import polygon
class LiveMeasure(DenseMeasure):
    def __init__(self,source,target,crop=None):
        self.target=json.loads(Path(target).read_text())
        if self.target.get('schema')!='V13-viewer-visible-v1':raise ValueError('Live viewer target required')
        self.parts=self.target['parts'];self.A=np.array(self.target['baseline_alignment']['matrix']);self.T=np.array(self.target['baseline_alignment']['translation'])
        self.inv=np.linalg.inv(self.A)
        self.raw_to_full=lambda p:2*(np.asarray(p)-self.T)@self.inv.T
        self.raw_poly={k:np.asarray(self.parts[k]['polygon'],float) for k in KEYS}
        self.raw_roi=np.array(self.target['forehead_roi'],float)
        if crop is None:
            p=self.raw_to_full(np.vstack([*self.raw_poly.values(),self.raw_roi]));mn=np.floor(p.min(0)-45).astype(int);mx=np.ceil(p.max(0)+45).astype(int)
            n=int(max(mx-mn));crop=(int(mn[0]),int(mn[1]),n)
        if not 100<=crop[2]<=1850:raise ValueError('計測範囲が対応外。輪郭・正面位置を確認してください。')
        self.crop=tuple(crop);self.origin=np.array(self.crop[:2]);self.p=CropProjector(source,self.crop);N=self.crop[2]
        self.map=lambda p:self.raw_to_full(p)-self.origin
        self.ref={k:polygon(N,self.map(v)) for k,v in self.raw_poly.items()};self.roi=polygon(N,self.map(self.raw_roi))
        self.ref['forehead']&=self.roi
        for s in 'LR':
            self.ref['iris_'+s]&=self.ref['eye_'+s];self.ref['pupil_'+s]&=self.ref['eye_'+s]&self.ref['iris_'+s]
        if any(not m.any() for m in self.ref.values()):raise ValueError('投影後の空輪郭')
        y,x=np.nonzero(self.ref['forehead']);self.hrows=np.linspace(y.min()+1,y.max()-1,120)
        self.raw_px_per_raster=float(np.linalg.norm(self.A[:,0])/2)
        self.native_px_per_raster=self.raw_px_per_raster*self.target['native_size'][0]/750
        self.nhair_names=[n for n in self.p.names if not n.startswith('Hair_')]
        self.ref_features={s:self.features(self.ref,s) for s in ('L','R','hair')}
