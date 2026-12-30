from PIL import Image,ImageDraw,ImageFont
import numpy as np,json
from scipy.ndimage import binary_erosion
from pathlib import Path
from portrait_measure_v13 import DenseMeasure
o=Path('out/v13/final');t='out/v13/trace/target_dense.json';old='out/v12/final/SILVER_REIGN_V12_12842_profile_review.glb';new=o/'SILVER_REIGN_V13_12842_profile_review.glb'
m0=DenseMeasure(old,t);m1=DenseMeasure(new,t,crop=m0.crop)
a=m0.masks();b=m1.masks();w=m0.ref
raw0=json.load(open('out/v13/root/v13_baseline.json'));raw1=json.load(open(o/'final_receipt.json'))['metrics']
A=m0.A;T=m0.T;inv=m0.inv;u=-inv@T;coef=(inv[0,0],inv[0,1],u[0],inv[1,0],inv[1,1],u[1])
uv=2*u-m0.origin;cm=(2*inv[0,0],2*inv[0,1],uv[0],2*inv[1,0],2*inv[1,1],uv[1])
def im(x):return Image.open(x).convert('RGB')
def aligned(x):return im(x).resize((768,768),Image.Resampling.LANCZOS).transform((750,750),Image.Transform.AFFINE,coef,Image.Resampling.BICUBIC,fillcolor=(20,20,20))
orig=im('inputs/12842.webp').resize((750,750),Image.Resampling.LANCZOS);pre=aligned('out/v12/final/fitted_head.png');post=aligned(o/'front.png')
colors={'forehead':'#52f3b2','eye_L':'#57dafa','eye_R':'#57dafa','iris_L':'#f3df62','iris_R':'#f3df62','pupil_L':'#ff7ac6','pupil_R':'#ff7ac6'}
def trace(x,masks):
    q=x.copy()
    for k,c in colors.items():
        z=masks[k];z=z&~binary_erosion(z,iterations=2)
        edge=Image.fromarray((z.astype('uint8')*255)).transform((750,750),Image.Transform.AFFINE,cm,Image.Resampling.NEAREST)
        q.paste(Image.new('RGB',(750,750),c),mask=edge)
    return q
FONT='/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'
def panel(items,cols,path,sz,foot):
    W,H=sz;rows=(len(items)+cols-1)//cols;L=38
    canvas=Image.new('RGB',(W*cols,(H+L)*rows+65),'#20242a');d=ImageDraw.Draw(canvas)
    for i,(name,pic) in enumerate(items):
        x=W*(i%cols);y=(H+L)*(i//cols)
        d.text((x+11,y+7),name,font=ImageFont.truetype(FONT,20),fill='white')
        canvas.paste(pic.resize((W,H),Image.Resampling.LANCZOS),(x,y+L))
    for j,f in enumerate(foot):d.text((12,(H+L)*rows+8+21*j),f,font=ImageFont.truetype(FONT,16),fill='white')
    canvas.save(path)
# Focus view preserves same crop in all panels, reference vs actual GLB masks.
crop=(210,98,585,355)
names=['REFERENCE: native trace','V12 before V13 re-fit','V13 final after 5 rounds']
imgs=[orig,pre,post]
overlays=[trace(orig,w),trace(pre,a),trace(post,b)]
v=raw1['visible_iou'];u=raw0['visible_iou']
panel([(n,x.crop(crop)) for n,x in zip(names,imgs)]+[(n+' / projected contours',x.crop(crop)) for n,x in zip(('Reference','V12','V13'),overlays)],3,o/'SILVER_REIGN_V13_12842_eye_forehead_comparison.png',(600,411),[
 f'Forehead {u["forehead"]*100:.1f}% -> {v["forehead"]*100:.1f}% | image-left eye {u["eye_R"]*100:.1f}% -> {v["eye_R"]*100:.1f}% | image-right eye {u["eye_L"]*100:.1f}% -> {v["eye_L"]*100:.1f}%',
 'Cyan: eye aperture | yellow: iris | magenta: pupil | green: exposed forehead. New dense contours, fixed camera / visible 2D IoU only.'])
panel([('Reference 12842',orig),('V12 / fixed registration',pre),('V13 / fixed registration',post),('V13 hair hidden',im(o/'nohair.png')),('V13 front',im(o/'front.png')),('V13 45 deg',im(o/'oblique.png')),('V13 side 90 deg',im(o/'side.png')),('V13 back 180 deg',im(o/'back.png'))],4,o/'SILVER_REIGN_V13_12842_multiview.png',(490,490),['Actual GLB renders, identical front registration. Dense visible-part metrics are not human likeness.'])
