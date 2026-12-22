import argparse,json
from pathlib import Path
from PIL import Image,ImageDraw

def render(image,report,output):
    im=Image.open(image).convert("RGB")
    draw=ImageDraw.Draw(im)
    for i,c in enumerate(report["candidates"],1):
        box=c["boxPx"]
        draw.rectangle(box,outline="yellow",width=3)
        draw.text((box[0],max(0,box[1]-16)),f'{i}: {c.get("viewHint","unknown")}',fill="yellow",stroke_width=1,stroke_fill="black")
        for k,(x,y) in c["landmarksPx"].items():
            draw.ellipse((x-1,y-1,x+1,y+1),fill="cyan")
            if k in ("1","33","263","61","291","10","152"):
                draw.text((x+3,y),k,fill="white",stroke_width=1,stroke_fill="black")
    im.save(output)
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("image")
    p.add_argument("report")
    p.add_argument("output")
    a=p.parse_args()
    render(a.image,json.loads(Path(a.report).read_text()),a.output)
