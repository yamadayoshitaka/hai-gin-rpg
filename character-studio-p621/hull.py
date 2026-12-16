"""CPU silhouette proposal, not an identity-accurate anatomical reconstruction."""
from pathlib import Path
import sys,json,numpy as np
from PIL import Image
from scipy.ndimage import binary_closing, gaussian_filter
from skimage.measure import marching_cubes
p=Path(sys.argv[1]);q=Path(sys.argv[2]);q.mkdir(parents=True,exist_ok=True)
m={k:np.array(Image.open(p/(k+'-mask.png')))>127 for k in ['front','rear','left','right']}
N=next(iter(m.values())).shape[0];X,Y,Z=np.indices((N,N,N));indices={'front':(N-1-Z,X),'rear':(N-1-Z,N-1-X),'left':(N-1-Z,N-1-Y),'right':(N-1-Z,Y)}
votes=sum(m[k][indices[k]].astype('uint8') for k in m)
def score(o):
    projections={'front':o.any(1).T[::-1],'rear':o.any(1).T[::-1,::-1],'left':o.any(0).T[::-1,::-1],'right':o.any(0).T[::-1]}
    return {k:float((v&m[k]).sum()/max(1,(v|m[k]).sum())) for k,v in projections.items()}
candidates=[votes>=4,votes>=3,binary_closing(votes>=3)]
valid=[o for o in candidates if o.sum()>100];assert valid,'No shared 3D volume'
o=max(valid,key=lambda a:sum(score(a).values()));v,f,_,_=marching_cubes(gaussian_filter(np.pad(o.astype(float),1),.65),.5);v-=1
stats=json.loads((p/'views.json').read_text()); scale=np.array([stats['front']['aspect'],stats['left']['aspect'],1.0]);v=(v/N-[.5,.5,0])*scale
np.savez(q/'hull.npz',vertices=v,faces=f)
(q/'silhouette.json').write_text(json.dumps({'four_measured_views_iou':score(o),'candidate_scores':[score(x) for x in valid],'six_additional_views':'unmeasured; no ground truth','method':'four-view orthographic visual hull; no anatomical guarantee'},indent=2))
