#!/usr/bin/env python3
"""DEV2 terrain atlas preprocessing: split 4x4 source, remove grid borders, edge-blend and export WebP.
Requires Pillow. Never touches DEV/STAGE/PROD."""
import argparse, json
from pathlib import Path
from PIL import Image
NAMES=["grass","meadow","flower_grass","forest_floor","dry_soil","dark_soil","rock","moss_rock","sand","gravel","moss","clover","snow","dirty_snow","pebbles","boulders"]
def run(source, output, tile_size=512, quality=82, border=5):
    image=Image.open(source).convert("RGB")
    w,h=image.size
    if not isinstance(tile_size,int) or tile_size<32 or tile_size%2 or not 1<=quality<=100:
        raise ValueError("tile_size must be an even integer >=32 and quality must be 1..100")
    if not isinstance(border,int) or border<0 or min(w,h)<4*(2*border+8):
        raise ValueError("atlas too small for 4x4 crop and border")
    output=Path(output); output.mkdir(parents=True,exist_ok=True)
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
        # Blend the periodic offset seam in the center, preserving outer edge continuity.
        # Blend across the two internal offset seams; opposite outer edges stay matched.
        pixels=shifted.load()
        width=max(8,tile_size//12)
        for k in range(-width,width):
            t=(k+width)/(2*width)
            x=(shift+k)%tile_size
            # Horizontal seam uses the original image content plus a subtle crossfade.
            for y in range(tile_size):
                a=pixels[(shift-width-1)%tile_size,y]
                b=pixels[(shift+width)%tile_size,y]
                pixels[x,y]=tuple(round(a[ch]*(1-t)+b[ch]*t) for ch in range(3))
        for k in range(-width,width):
            t=(k+width)/(2*width)
            y=(shift+k)%tile_size
            for x in range(tile_size):
                a=pixels[x,(shift-width-1)%tile_size]
                b=pixels[x,(shift+width)%tile_size]
                pixels[x,y]=tuple(round(a[ch]*(1-t)+b[ch]*t) for ch in range(3))
        # Force periodic boundary continuity on both axes. Without this step,
        # offsetting the source alone leaves mismatched outermost texels.
        px=shifted.load()
        edge_width=max(2,min(tile_size//16,16))
        for y in range(tile_size):
            left=px[0,y]; right=px[tile_size-1,y]
            shared=tuple((left[c]+right[c])//2 for c in range(3))
            for k in range(edge_width):
                t=(edge_width-k)/edge_width
                for xx in (k,tile_size-1-k):
                    original=px[xx,y]
                    px[xx,y]=tuple(round(original[c]*(1-t)+shared[c]*t) for c in range(3))
        for x in range(tile_size):
            top=px[x,0]; bottom=px[x,tile_size-1]
            shared=tuple((top[c]+bottom[c])//2 for c in range(3))
            for k in range(edge_width):
                t=(edge_width-k)/edge_width
                for yy in (k,tile_size-1-k):
                    original=px[x,yy]
                    px[x,yy]=tuple(round(original[c]*(1-t)+shared[c]*t) for c in range(3))
        filename=f"{name}.webp"; shifted.save(output/filename,"WEBP",quality=quality,method=6)
        manifest["tiles"].append({"id":f"TERRAIN_{i+1:03d}","material":name,"texture":filename,"repeat":True,"approved":False})
    (output/"manifest.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source");p.add_argument("output")
    p.add_argument("--tile-size",type=int,default=512)
    p.add_argument("--quality",type=int,default=82)
    a=p.parse_args();run(a.source,a.output,a.tile_size,a.quality)
