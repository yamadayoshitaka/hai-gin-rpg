"""Original skin color atlas from CC0 MPFB anatomical UV masks; optional authorized texture."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
def make_skin(assets,out,skin=None,tone=(184,133,109),lip_options=None):
    lip_options=lip_options or {}
    lip_color=lip_options.get('color',[151,69,78])
    if len(lip_color)!=3 or any(not 0<=v<=255 for v in lip_color):raise ValueError('lip color')
    lip_gloss=float(lip_options.get('gloss',.3))
    lip_detail=float(lip_options.get('detail',.4))
    if not 0<=lip_gloss<=1 or not 0<=lip_detail<=1:raise ValueError('lip texture settings')
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if skin:
        src=Image.open(skin).convert('RGB')
        src.resize((2048,2048),Image.Resampling.LANCZOS).save(out/'skin_albedo.png')
    else:
        size=2048;rng=np.random.default_rng(41)
        def noise(n):
            q=Image.fromarray(rng.integers(0,255,(n,n),dtype=np.uint8)).resize((size,size),Image.Resampling.BICUBIC)
            return np.asarray(q,dtype=np.float32)/255-.5
        low=noise(48);mid=noise(256);high=noise(1536)
        color=np.zeros((size,size,3),dtype=np.float32)+np.asarray(tone)
        color+=(low*7+mid*3+high*2)[...,None]*np.array([1,.83,.72])
        def mask(n):return np.asarray(Image.open(Path(assets)/'mpfb'/('mpfb_'+n+'.jpg')).convert('L').resize((size,size)),dtype=np.float32)/255
        for key,target,opacity in [('face',(197,146,122),.19),('ears',(188,104,91),.48),('eyelids',(157,95,92),.45),('lips',tuple(lip_color),.80),('inside-mouth',(85,37,43),.95),('fingernails',(204,157,149),.65),('toenails',(204,157,149),.6)]:
            a=mask(key)[...,None]*opacity;color=color*(1-a)+np.asarray(target)*a
        # UV-mask-constrained fine vertical lip striations; avoid affecting surrounding skin.
        lipmask=mask('lips')
        stripes=np.sin(np.arange(size,dtype=np.float32)*.22)[None,:]
        stripes=stripes+.4*np.sin(np.arange(size,dtype=np.float32)[None,:]*.53)
        color+=lipmask[...,None]*stripes[...,None]*(2.8*lip_detail)
        Image.fromarray(np.uint8(np.clip(color,0,255))).save(out/'skin_albedo.png')
        rough=np.clip(154+low*20+mid*12+high*8-mask('lips')*(20+75*lip_gloss)-mask('eyelids')*10,50,230)
        Image.fromarray(rough.astype('uint8')).save(out/'skin_roughness.png')
        # Low-amplitude detail normal from seeded procedural pore height, not photo relief.
        h=mid*.06+high*.025+lipmask*(stripes*.025*lip_detail);gy,gx=np.gradient(h);norm=np.stack((-gx*2,-gy*2,np.ones_like(h)),axis=-1);norm/=np.linalg.norm(norm,axis=-1,keepdims=True)
        Image.fromarray(np.uint8((norm*.5+.5)*255)).save(out/'skin_normal.png')
    if skin:
        # Authorized albedo must not silently inherit stale maps from another identity.
        neutral=np.full((2048,2048),154,dtype=np.uint8)
        Image.fromarray(neutral).save(out/'skin_roughness.png')
        flat=np.zeros((2048,2048,3),dtype=np.uint8);flat[:]=[128,128,255]
        Image.fromarray(flat).save(out/'skin_normal.png')
    return out/'skin_albedo.png'

def make_eye(assets,out,options):
    src=Image.open(Path(assets)/'makehuman/data/eyes/materials/brown_eye.png').convert('RGB')
    pix=np.asarray(src,dtype=np.float32);h,w=pix.shape[:2]; yy,xx=np.mgrid[0:h,0:w]
    color=np.asarray(options.get('iris_color',[.56,.36,.20]));scale=float(options.get('iris_scale',1));pupil=float(options.get('pupil_scale',1))
    if color.shape!=(3,) or np.any(color<0) or np.any(color>1) or not .8<=scale<=1.18 or not .65<=pupil<=1.45:raise ValueError('eye settings')
    detail=float(options.get('iris_detail',.35))
    tint_strength=float(options.get('tint_strength',.65))
    brightness=float(options.get('iris_brightness',1.))
    if not 0<=tint_strength<=1 or not .65<=brightness<=1.8:raise ValueError('iris tint settings')
    if not 0<=detail<=1:raise ValueError('iris detail')
    outpix=pix.copy()
    for cx,cy in [(722,302),(300,726)]:
        radius=np.hypot(xx-cx,yy-cy);iris_r=120*scale;pupil_r=37*pupil*scale
        # Piecewise radial remap preserves original texture beyond iris; lerp boundaries.
        mapped=np.where(radius<pupil_r,radius*37/pupil_r,np.where(radius<iris_r,37+(radius-pupil_r)*83/max(1,iris_r-pupil_r),120+(radius-iris_r)*(180-120)/max(1,180-iris_r)))
        s=np.where(radius>0,mapped/np.maximum(radius,1),1)
        sx=np.clip(np.rint(cx+(xx-cx)*s),0,w-1).astype(int);sy=np.clip(np.rint(cy+(yy-cy)*s),0,h-1).astype(int)
        region=radius<180; patch=pix[sy,sx];iris=(radius>pupil_r)&(radius<iris_r)
        lum=patch.mean(-1)[...,None];tint=np.clip((lum*brightness+14*(brightness-1))*(color/max(.1,float(color.mean()))),0,255)
        angle=np.arctan2(yy-cy,xx-cx)
        radial=np.sin(angle*68+radius*.13)*.5+np.sin(angle*113-radius*.08)*.25
        fibrous=(radial*32*detail)[...,None]
        patch=np.where(iris[...,None],np.clip((1-tint_strength)*patch+tint_strength*tint+fibrous,0,255),patch)
        outpix[region]=patch[region]
    p=Path(out)/'eye_albedo.png';Image.fromarray(outpix.astype('uint8')).save(p)
    # Neutral tangent-space normal; controlled roughness avoids an unlit white eye.
    rough=np.full((h,w),58,dtype=np.uint8)
    for cx,cy in [(722,302),(300,726)]:
        radius=np.hypot(xx-cx,yy-cy)
        rough[radius<120*scale]=82
    Image.fromarray(rough).save(Path(out)/'eye_roughness.png')
    normal=np.zeros((h,w,3),dtype=np.uint8);normal[:]=[128,128,255]
    Image.fromarray(normal).save(Path(out)/'eye_normal.png')
    return p

