"""Arrange unaltered actual GLB renders for direct same-camera comparison."""
import argparse
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
def label(d,xy,text,size=30,color=(231,236,241)):
    try:f=ImageFont.truetype(FONT,size)
    except OSError:f=ImageFont.truetype('DejaVuSans.ttf',size)
    d.text(xy,text,fill=color,font=f)
def run(in_dir,after_dir,out_dir):
    p,q,o=map(Path,(in_dir,after_dir,out_dir));o.mkdir(exist_ok=True)
    before=Image.open(p/'baseline_face.png').convert('RGB');after=Image.open(q/'after_face.png').convert('RGB');assert before.size==after.size
    w,h=before.size
    face=Image.new('RGB',(2*w,h+120),(22,26,32));face.paste(before,(0,52));face.paste(after,(w,52));d=ImageDraw.Draw(face)
    label(d,(20,7),'V9  改修前');label(d,(w+20,7),'V10  改修後')
    label(d,(20,h+66),'同一カメラ・照明・実GLB / 原画を用いた一致率評価ではない',22,(180,192,205))
    face.save(o/'SILVER_REIGN_V10_face_before_after.png')
    names=[('head','正面'),('oblique','斜め45°'),('side','側面90°'),('back','背面180°')]
    sz=Image.open(p/'before_head.png').size;w,h=sz
    im=Image.new('RGB',(4*w,2*(h+50)+44),(22,26,32));d=ImageDraw.Draw(im)
    for j,(n,txt) in enumerate(names):
        for row,(r,root,prefix) in enumerate([('V9',p,'before'),('V10',q,'after')]):
            pic=Image.open(root/(prefix+'_'+n+'.png')).convert('RGB');assert pic.size==sz
            x=j*w;y=row*(h+50)
            label(d,(x+14,y+6),r+' '+txt,27);im.paste(pic,(x,y+50))
    label(d,(15,2*(h+50)+4),'同一条件の実GLBレンダリング / 髪あり、前後比較',24,(180,192,205));im.save(o/'SILVER_REIGN_V10_hair_multiview.png')
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for k in ('in_dir','after_dir','out_dir'):p.add_argument(k)
    run(**vars(p.parse_args()))
