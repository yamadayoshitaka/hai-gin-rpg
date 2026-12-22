"""Original repeatable material maps, independent from reference-art projections."""
import json, math, hashlib, sys
from pathlib import Path
import numpy as np
from PIL import Image
root=Path(__file__).resolve().parents[2]
N=512
y,x=np.mgrid[0:N,0:N]/N
rng=np.random.default_rng(340)
def waves(x,y,periods=(1,2,4,8,16,32),seed=14):
    r=np.random.default_rng(seed); z=np.zeros_like(x)
    for i,f in enumerate(periods):
        z+=np.sin(2*np.pi*(x*f+y*(f//2+1))+r.uniform(0,2*np.pi))*0.52**i
        z+=np.cos(2*np.pi*(y*f-x*(f//2+1))+r.uniform(0,2*np.pi))*0.27**i
    return z
noise=waves(x,y)+.11*rng.normal(size=x.shape)
def save(mid,base,height,repeat,rough):
    dst=root/'textures'/'room-r2'/mid;dst.mkdir(parents=True,exist_ok=True)
    Image.fromarray(np.uint8(np.clip(base,0,255))).save(dst/'basecolor.jpg',quality=92,subsampling=0)
    dx=(np.roll(height,-1,1)-np.roll(height,1,1))*5;dy=(np.roll(height,-1,0)-np.roll(height,1,0))*5
    n=np.stack([-dx,dy,np.ones_like(dx)],-1);n/=np.linalg.norm(n,axis=-1)[...,None]
    Image.fromarray(np.uint8((n*.5+.5)*255)).save(dst/'normal.png')
    return dict(baseColor=str((dst/'basecolor.jpg').relative_to(root)),normal=str((dst/'normal.png').relative_to(root)),tileSizeM=repeat,roughness=rough,sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dst.glob('*'))},source='original deterministic periodic material generation',resolutionPx=[N,N])
def tone(rgb,d):return np.array(rgb,dtype=float)+d[...,None]
out={}
# Fine grain along X, separate plank joints when used on floors.
grain=np.sin(2*np.pi*(y*44+0.32*np.sin(2*np.pi*x*2)+.11*noise))
finer=np.sin(2*np.pi*(y*103+.14*np.sin(x*2*np.pi)+.14*noise))
h=grain*.13+finer*.04+noise*.08
out['WOOD_DARK_OAK']=save('WOOD_DARK_OAK',tone([101,65,39],h*75),h,[.9,.48],.72)
planks=np.minimum((y*4)%1,1-(y*4)%1);joint=np.clip(planks/.035,0,1)
out['WOOD_FLOOR_OAK']=save('WOOD_FLOOR_OAK',tone([126,87,52],h*65-33*(1-joint)+7*np.sin(2*np.pi*np.floor(y*4)/4)),h*.7-.35*(1-joint),[1.8,.8],.76)
# Staggered stone courses, tileable jittered mortar and variation.
rows=5;cols=4
row=np.floor(y*rows).astype(int);offset=(row%2)*.5
xx=x*cols+offset;iy=(y*rows)%1;ix=xx%1
m=np.minimum(np.minimum(ix,1-ix),np.minimum(iy,1-iy));edge=np.clip((m-.025)/.066,0,1)
cell=np.sin(2*np.pi*((np.floor(xx)%cols)/cols+row/rows*2))*.8+np.cos(2*np.pi*row/rows)
h=edge*.5+noise*.085
rgb=tone([118,111,101],noise*10+cell*13);rgb=rgb*edge[...,None]+np.array([62,60,54])*(1-edge[...,None])
out['STONE_GREY_DRAFT']=save('STONE_GREY_DRAFT',rgb,h,[1.5,1.0],.92)
p=waves(x,y,(1,2,4,8,16,32,64),17)*.17+noise*.04
out['PLASTER_WARM_DRAFT']=save('PLASTER_WARM_DRAFT',tone([204,188,155],p*24),p,[1.1,1.1],.91)
# Tiled roof with overlapping slate courses, shadows in the course lap.
row=np.floor(y*7).astype(int);xx=x*5+(row%2)*.5;ix=xx%1;iy=y*7%1
edge=np.clip(np.minimum(ix,1-ix)/.06,0,1)*np.clip(iy/.13,0,1)
var=np.sin(np.floor(xx)%5*1.7+row*1.6)
h=.45*edge+noise*.045
out['SLATE_DRAFT']=save('SLATE_DRAFT',tone([69,83,91],noise*7+var*9-25*(1-edge)),h,[1.6,1.7],.85)
weave=(np.sin(x*2*np.pi*110)+np.sin(y*2*np.pi*110))*.025+noise*.025
out['FABRIC_LINEN']=save('FABRIC_LINEN',tone([211,196,164],weave*110),weave,[.45,.45],.96)
out['FABRIC_TEAL']=save('FABRIC_TEAL',tone([49,90,83],weave*95),weave,[.45,.45],.92)
# Original repeated geometric rug design, no cultural symbols.
d=np.minimum(np.abs((x-.5)*2),np.abs((y-.5)*2))
border=np.minimum(np.minimum(x,1-x),np.minimum(y,1-y));pattern=(np.abs((x*5)%1-.5)+np.abs((y*8)%1-.5))<.22
rgb=np.zeros((N,N,3))+[119,46,38];rgb[(border<.085)&(border>.025)]=[185,151,91];rgb[pattern&(border>.12)]=[184,141,81];rgb+=weave[...,None]*65
out['FABRIC_RUG_RED']=save('FABRIC_RUG_RED',rgb,weave,[1.3,2.0],.96)
out['FABRIC_BLACK_DRAFT']=save('FABRIC_BLACK_DRAFT',tone([43,43,42],weave*80),weave,[.45,.45],.95)
(root/'unified'/'engine'/'room-materials.json').write_text(json.dumps(out,indent=2)+'\n')
print('generated',len(out),'original PBR base + normal maps')
