"""P624 stage 1: rounded four-view carving, no existing mesh input.
Input: four aligned square HEAD masks (not hair masks), white foreground.
Axes: X right, Y rear, Z up; common scale and center required.
This stage reconstructs the outer envelope, not hidden facial anatomy.
"""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter
from skimage.measure import marching_cubes

VIEWS=('front','rear','left','right')

def carve(masks, softness=2.0, smoothing=1.0):
    n=masks['front'].shape[0]
    assert 32<=n<=192
    assert all(m.shape==(n,n) and 0<m.sum()<m.size for m in masks.values())
    # Positive inside. Smooth minimum rounds the right-angle intersections
    # of orthogonal extrusions rather than just smoothing mesh normals.
    x,y,z=np.ogrid[:n,:n,:n]
    coords={'front':(n-1-z,x),'rear':(n-1-z,n-1-x),
            'left':(n-1-z,n-1-y),'right':(n-1-z,y)}
    field=None
    for k in VIEWS:
        m=masks[k]
        sdf=(distance_transform_edt(m)-distance_transform_edt(~m)).astype(np.float32)
        a=sdf[coords[k]]
        field=a if field is None else -softness*np.logaddexp(-field/softness,-a/softness)
    field=gaussian_filter(field,smoothing)
    occ=field>0
    assert occ.any(),'No common head volume: check alignment'
    projections={'front':occ.any(1).T[::-1], 'rear':occ.any(1).T[::-1,::-1],
                 'left':occ.any(0).T[::-1,::-1], 'right':occ.any(0).T[::-1]}
    iou={k:float((projections[k]&masks[k]).sum()/(projections[k]|masks[k]).sum()) for k in VIEWS}
    v,f,_,_=marching_cubes(np.pad(field,1,constant_values=-n),0,allow_degenerate=False)
    v=(v-1-(n-1)/2)/(n-1)
    return v,f,iou

def main():
    p=argparse.ArgumentParser()
    p.add_argument('input',type=Path);p.add_argument('output',type=Path)
    p.add_argument('--resolution',type=int,default=128)
    p.add_argument('--synthetic',action='store_true')
    a=p.parse_args();n=a.resolution
    assert 32<=n<=192
    if a.synthetic:
        y,x=np.mgrid[:n,:n];m=((x-(n-1)/2)/(n*.32))**2+((y-(n-1)/2)/(n*.42))**2<1
        masks={k:m.copy() for k in VIEWS}
    else:
        masks={}
        for k in VIEWS:
            im=Image.open(a.input/(k+'-head-mask.png')).convert('L')
            assert im.width==im.height,'Use aligned square head masks'
            masks[k]=np.asarray(im.resize((n,n),Image.Resampling.NEAREST))>127
    a.output.mkdir(parents=True,exist_ok=True)
    candidates=[]
    for softness in (1.,2.,3.):
        v,f,iou=carve(masks,softness,1.)
        candidates.append((min(iou.values()),softness,v,f,iou))
    # Prefer rounding only among candidates with acceptable silhouette fidelity.
    best=max(candidates,key=lambda c:(c[0]>=.90,c[1] if c[0]>=.90 else c[0]))
    score,softness,v,f,iou=best
    np.savez_compressed(a.output/'rounded-head.npz',vertices=v,faces=f)
    report={'stage':'outer envelope only','synthetic':a.synthetic,'existing_glb_used':False,
            'resolution':n,'softness_voxels':softness,'iou':iou,'vertices':len(v),'triangles':len(f),
            'silhouette_gate':score>=.90,'visual_approved':False,
            'candidates':[{'softness':c[1],'iou':c[4]} for c in candidates]}
    (a.output/'carve-audit.json').write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
    assert score>=.90,'Silhouette gate failed'
if __name__=='__main__':main()
