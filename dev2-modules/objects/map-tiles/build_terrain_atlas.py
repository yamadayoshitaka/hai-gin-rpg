#!/usr/bin/env python3
"""DEV2 terrain atlas preprocessing: split 4x4 source, remove grid borders, edge-blend and export WebP.
Requires Pillow. Never touches DEV/STAGE/PROD."""
import argparse, json
from pathlib import Path
from PIL import Image, ImageFilter
NAMES=["grass","meadow","flower_grass","forest_floor","dry_soil","dark_soil","rock","moss_rock","sand","gravel","moss","clover","snow","dirty_snow","pebbles","boulders"]
def run(source, output, tile_size=512, quality=82, border=5):
    image=Image.open(source).convert("RGB")
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
    w,h=image.size
    manifest={"version":1,"source":str(source),"tileSize":tile_size,"tiles":[],"note":"Images are material references; seamless geometry and animation require viewer integration."}
    for i,name in enumerate(NAMES):
        x,y=i%4,i//4
        tile=image.crop((round(x*w/4)+border,round(y*h/4)+border,round((x+1)*w/4)-border,round((y+1)*h/4)-border))
        tile=tile.resize((tile_size,tile_size),Image.Resampling.LANCZOS)
        # Make opposite edges match via periodic offset and a soft central crossfade.
        shift=tile_size//2
        shifted=Image.new("RGB",tile.size)
        shifted.paste(tile.crop((shift,shift,tile_size,tile_size)),(0,0))
        shifted.paste(tile.crop((0,shift,shift,tile_size)),(shift,0))
        shifted.paste(tile.crop((shift,0,tile_size,shift)),(0,shift))
        shifted.paste(tile.crop((0,0,shift,shift)),(shift,shift))
        # Offset does not guarantee seamlessness; blend opposing margins.
        pixels=shifted.load()
        width=max(8,tile_size//10)
        for k in range(width):
            t=(k+1)/(width+1)
            for j in range(tile_size):
                a=pixels[k,j]; b=pixels[tile_size-width+k,j]
                m=tuple(round(a[c]*(1-t)+b[c]*t) for c in range(3))
                pixels[k,j]=m; pixels[tile_size-width+k,j]=m
        for k in range(width):
            t=(k+1)/(width+1)
            for j in range(tile_size):
                a=pixels[j,k]; b=pixels[j,tile_size-width+k]
                m=tuple(round(a[c]*(1-t)+b[c]*t) for c in range(3))
                pixels[j,k]=m; pixels[j,tile_size-width+k]=m
        filename=f"{name}.webp"; shifted.save(output/filename,"WEBP",quality=quality,method=6)
        manifest["tiles"].append({"id":f"TERRAIN_{i+1:03d}","material":name,"texture":filename,"repeat":True})
    (output/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source");p.add_argument("output")
    p.add_argument("--tile-size",type=int,default=512)
    p.add_argument("--quality",type=int,default=82)
    a=p.parse_args();run(a.source,a.output,a.tile_size,a.quality)
