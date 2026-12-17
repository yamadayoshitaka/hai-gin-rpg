"""Create qualitative four-view comparison using actual rendered GLB and source sheet.
Independent framing; this is NOT a silhouette or registration score.
"""
import argparse
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps, ImageFont
def main():
    p=argparse.ArgumentParser();p.add_argument("sheet",type=Path);p.add_argument("render_dir",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    source=Image.open(a.sheet).convert("RGB")
    if source.size!=(1536,1024):raise ValueError("Reina sheet geometry mismatch")
    canvas=Image.new("RGB",(1600,1000),(235,237,240));d=ImageDraw.Draw(canvas)
    font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",22)
    small=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",17)
    d.text((20,15),"REINA | Source vs. actual GLB (CPU render)",font=font,fill=(20,25,32))
    d.text((20,48),"Separate framing; clothing in source only; no quantitative registration.",font=small,fill=(50,55,65))
    # All four are from full-body panels, with the long hair retained.
    crops={"front":(65,400,225,625),"right":(295,400,440,625),"back":(515,400,685,625),"left":(790,400,935,625)}
    def place(im,x,y,w,h):
        im=ImageOps.contain(im,(w,h),Image.Resampling.LANCZOS)
        canvas.paste(im,(x+(w-im.width)//2,y+(h-im.height)//2))
    for i,(v,box) in enumerate(crops.items()):
        x=400*i;d.text((x+16,89),v.upper()+" | REFERENCE",font=font,fill=(20,25,32))
        place(source.crop(box),x+10,123,380,340)
        d.text((x+16,475),v.upper()+" | GLB",font=font,fill=(20,25,32))
        with Image.open(a.render_dir/(v+".png")) as im:place(im.convert("RGB"),x+10,511,380,480)
    canvas.save(a.output,quality=93)
if __name__=="__main__":main()
