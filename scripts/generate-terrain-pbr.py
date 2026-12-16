"""Generate periodic terrain maps offline; requires numpy and Pillow."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image

PALETTES = {
    "grass": ((61,99,37), .88), "soil": ((121,92,63), .91),
    "wasteland": ((151,123,88), .93), "gravel": ((143,133,120), .88),
    "rock": ((115,112,107), .79), "stone": ((138,134,124), .76),
    "brick": ((153,87,63), .87), "moss": ((75,112,43), .94),
    "sand": ((194,170,127), .86), "char": ((49,44,40), .95),
}

def generate(name, index, size, root):
    rng = np.random.default_rng(7301+index)
    x = np.arange(size,dtype=np.float32)[None,:]/size
    y = x.T
    def wave(a,b):
        return np.sin(2*np.pi*(a*x+b*y)+rng.uniform(0,2*np.pi))
    broad = wave(3,2)*.08+wave(7,-5)*.04
    detail = wave(113,97)*.025+wave(347,-229)*.012
    grain = rng.random((size,size),dtype=np.float32)-.5
    h = .5+broad+detail+grain*.055
    if name in ("stone","brick"):
        rows = 12 if name=="brick" else 8
        v = y*rows
        u = x*8+(np.floor(v)%2)*.5
        edge = np.minimum(np.minimum(u%1,1-u%1),np.minimum(v%1,1-v%1))
        h -= .24*np.maximum(0,1-edge/.065)
    elif name in ("rock","wasteland","gravel","char"):
        freq = 48 if name=="gravel" else 12
        fissure = np.abs(wave(freq,3)+.4*wave(5,9))
        h -= .18*np.maximum(0,1-fissure/.16)
    elif name in ("grass","moss"):
        h += .06*np.maximum(0,wave(211,37))*np.maximum(0,wave(41,193))
    elif name=="sand":
        h += .035*wave(4,24)
    h = np.clip(h,0,1)
    color, rough = PALETTES[name]
    def save(kind, array):
        img=Image.fromarray(np.clip(array,0,255).astype(np.uint8))
        for n in sorted(set([size, min(size,1024)]),reverse=True):
            if n>size: continue
            dest=root/str(n)/name
            dest.mkdir(parents=True,exist_ok=True)
            out=img if n==size else img.resize((n,n),Image.Resampling.LANCZOS)
            if kind=="normal" and n!=size:
                a=np.asarray(out,dtype=np.float32)/127.5-1
                a/=np.maximum(np.linalg.norm(a,axis=2,keepdims=True),1e-6)
                out=Image.fromarray(np.clip((a+1)*127.5,0,255).astype(np.uint8))
            out.save(dest/(kind+".png"))
    save("basecolor",np.stack([c+(h-.5)*150 for c in color],axis=2))
    dx=(np.roll(h,1,1)-np.roll(h,-1,1))*2
    dy=(np.roll(h,-1,0)-np.roll(h,1,0))*2
    length=np.sqrt(dx*dx+dy*dy+1)
    save("normal",np.stack([(1+dx/length)*127.5,(1+dy/length)*127.5,(1+1/length)*127.5],axis=2))
    avg=sum(np.roll(h,k,axis) for axis in (0,1) for k in (-4,4))/4
    ao=1-np.clip((avg-h)*1.5,0,.35)
    # glTF-compatible packed occlusion/roughness/metallic; terrain is nonmetallic.
    save("orm",np.stack([ao*255,np.clip(rough+(h-.5)*.18,0,1)*255,np.zeros_like(h)],axis=2))

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--size",type=int,default=2048,choices=[256,512,1024,2048,4096])
    p.add_argument("--output",type=Path,default=Path("generated/terrain-pbr"))
    p.add_argument("--material",choices=PALETTES)
    args=p.parse_args()
    for i,name in enumerate(PALETTES):
        if args.material is None or name==args.material:
            generate(name,i,args.size,args.output)
