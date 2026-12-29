#!/usr/bin/env python3
"""Build deterministic provisional terrain PBR triplets for missing Erindor refs.

These are functional placeholder maps, not photorealistic approvals. Never overwrite
existing source art; keep each generated material separately reviewable.
"""
import argparse
import json
import math
import random
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[2]
REGISTRY=ROOT/'registry.json'
PALETTES={
 'cliff_slope':(99,91,81),'coast_inland':(170,151,115),
 'forest_grass':(63,92,52),'grass_rock':(92,100,72),
 'mountain_pass':(112,106,93),'plateau':(124,115,90),
 'road_gravel':(121,115,105),'snow_rock':(181,184,179),
 'riverbed':(101,94,82)
}
def image_for(material,channel,size=256):
    seed=sum((i+1)*ord(c) for i,c in enumerate(material))
    rng=random.Random(seed)
    # Periodic Fourier harmonics produce tileable surface variation.
    harmonics=[(rng.randint(1,9),rng.randint(1,9),rng.random()*math.tau,rng.uniform(0.12,0.4)) for _ in range(12)]
    values=[]
    for y in range(size):
        row=[]
        for x in range(size):
            a=sum(amp*math.sin(math.tau*(fx*x+fy*y)/size+phase) for fx,fy,phase,amp in harmonics)
            row.append(a)
        values.append(row)
    if channel=='normal':
        img=Image.new('RGB',(size,size));pix=img.load()
        for y in range(size):
            for x in range(size):
                dx=(values[y][(x+1)%size]-values[y][(x-1)%size])*.35
                dy=(values[(y+1)%size][x]-values[(y-1)%size][x])*.35
                n=(-dx,-dy,1.0);l=math.sqrt(sum(v*v for v in n))
                pix[x,y]=tuple(max(0,min(255,round((v/l*.5+.5)*255))) for v in n)
    else:
        img=Image.new('RGB',(size,size));pix=img.load()
        base=PALETTES[material]
        for y in range(size):
            for x in range(size):
                v=values[y][x]
                if channel=='albedo':
                    pix[x,y]=tuple(max(0,min(255,round(c+v*24))) for c in base)
                else:
                    k=max(70,min(245,round(194+v*15)))
                    pix[x,y]=(k,k,k)
    return img
def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args()
    registry=json.loads(REGISTRY.read_text())
    made=[];missing=[]
    for item in registry['items']:
        if item.get('assetType')!='pbr_surface':continue
        for channel,ref in item['pbrMaps'].items():
            if channel not in ('baseColor','normal','roughness'):continue
            p=ROOT/ref
            if p.exists():continue
            missing.append(str(p.relative_to(ROOT)))
            if args.check:continue
            stem=p.stem
            material=next((k for k in PALETTES if stem.startswith(k+'_')),None)
            suffix={'baseColor':'_albedo','normal':'_normal','roughness':'_roughness'}[channel]
            if material is None or stem!=material+suffix or p.suffix!='.webp':
                raise ValueError('Unrecognized missing material: '+ref)
            p.parent.mkdir(parents=True,exist_ok=True)
            image_for(material,suffix[1:]).save(p,'WEBP',quality=92,method=6)
            made.append(str(p.relative_to(ROOT)))
    if args.check and missing:raise SystemExit('Missing provisional PBR images: '+str(len(missing)))
    print(json.dumps({'generated':made,'missing_before':len(missing),'quality':'provisional procedural only'},ensure_ascii=False))
if __name__=='__main__':main()
