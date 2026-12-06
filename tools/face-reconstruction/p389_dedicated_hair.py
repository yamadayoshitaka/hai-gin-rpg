"""P389 actual generated hair-only source, diagnostic registration, never release."""
from pathlib import Path
import os,json,hashlib,shutil
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from scipy import ndimage as ndi
OUT=Path("work/p389"); ROOT=OUT/"input"
N=("front","left45","left90","back","right90","right45")
def mask(im):
    a=np.asarray(im.convert("RGB"),dtype=np.int16)
    r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
    bg=(r-g>40)&(b-g>25)&(r>85)&(b>70)
    m=~bg
    # Exclude small stray JPEG / border fragments; no fill of true holes.
    lab,k=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0
    good=np.flatnonzero(cnt>=max(16,m.size*.001));good=good[good!=0]
    return np.isin(lab,good)
def rgba(im,m):
    a=np.array(im.convert("RGBA"));a[:,:,3]=m*255;a[~m,:3]=0
    return Image.fromarray(a)
def save_mask(p,m):
    Image.fromarray(np.uint8(m)*255).save(p)
def review_grid(pics,path,cols=6):
    w,h=300,340;can=Image.new("RGB",(cols*w,((len(pics)+cols-1)//cols)*h),(32,35,40));d=ImageDraw.Draw(can)
    for i,(n,im) in enumerate(pics):
        x=i%cols*w;y=i//cols*h
        im=im.convert("RGBA");im.thumbnail((w-12,h-32));can.paste(im,(x+(w-im.width)//2,y+5),im)
        d.text((x+5,y+h-22),n,fill="white")
    can.save(path,quality=94)
def prepare():
    OUT.mkdir(parents=True,exist_ok=True);ROOT.mkdir(parents=True,exist_ok=True)
    src=Path(os.environ["FACE_SHEET"])
    ref=Path("tools/face-reconstruction/reference/p389")/(os.environ["CHARACTER_ID"]+"_hair.jpg")
    assert src.is_file() and ref.is_file(),"original 34 and dedicated hair sheet required"
    im=Image.open(ref).convert("RGB");assert im.size==(1536,1024),"P389 reference layout mismatch"
    original=Image.open(src);assert original.width*2==original.height*3,"original 34 sheet layout mismatch"
    shutil.copyfile(src,ROOT/"face_sheet.png")
    out=ROOT/"hair_only";out.mkdir(exist_ok=True)
    # Source has labels and borders outside the measured rectangles.
    e=[90,327,565,807,1046,1294,1535];records={};pics=[]
    manifest={"version":1,"coordinate_space":"native_hair_crop","source":"P389 dedicated generated image, independently framed","views":{},"review_only":True}
    for i,n in enumerate(N):
        box=(e[i]+4,64,e[i+1]-4,373);raw=im.crop(box);m=mask(raw);yy,xx=np.nonzero(m)
        assert .07<m.mean()<.9 and len(xx)>300,n+" invalid foreground"
        a=np.array(raw,dtype=np.int16);r,g,b=a[:,:,0],a[:,:,1],a[:,:,2]
        blue=m&(b>r*.90)&(b>g*1.09)&(r<125)
        blue=ndi.binary_closing(blue,iterations=1)&m
        hm=m&~blue
        pic=rgba(raw,hm);pic.save(out/(n+".png"))
        w,h=raw.size;X,Y=np.meshgrid(np.arange(w)/w,np.arange(h)/h)
        # Approximate semantic selections from this source's actual pixels.
        # Part panels below remain independent references, not registered masks.
        parts={}
        if n in ("front","back"):
            if n=="front":
                parts["sideburn"]=hm&(Y>.43)&((X<.36)|(X>.64))
            else:
                parts["loose"]=hm&(Y>.47)
                parts["braid"]=hm&(Y>.12)&(Y<.34)&((X<.43)|(X>.57))
        elif n in ("left90","right90"):
            anterior=(X<.43) if n=="left90" else (X>.57)
            parts["sideburn"]=hm&(Y>.42)&anterior
            parts["loose"]=hm&(Y>.45)&~anterior
            parts["braid"]=hm&(Y>.12)&(Y<.34)&~anterior
        if n in ("back","left90","right90"):
            parts["ribbon"]=blue
        ent={"image":n+".png","parts":{}}
        for label,pm in parts.items():
            if pm.sum()<24:continue
            fn=n+"_"+label+".png";save_mask(out/fn,pm);ent["parts"][label]=fn
        manifest["views"][n]=ent
        records[n]={"native_size":list(raw.size),"box":box,"subject_bbox":[int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)],"boundary_contact":bool(m[0].any() or m[-1].any() or m[:,0].any() or m[:,-1].any()),"part_masks":list(ent["parts"])}
        pics.append((n,pic))
    # Keep all actual standalone components and detail crops as reference.
    e=[90,286,449,609,784,976,1186,1360,1535]
    parts=("fringe","sideburn_left","sideburn_right","side_lock_left","side_lock_right","rear_hair","braid_left","braid_right")
    for i,n in enumerate(parts):
        p=im.crop((e[i]+4,424,e[i+1]-4,605));m=mask(p);q=rgba(p,m);q.save(OUT/("part_"+n+".png"));pics.append((n,q))
    e=[90,316,578,793,1046,1301,1535]
    for i,n in enumerate(("braid_detail","ribbon_detail","strand_texture","crown_detail","nape_detail","braid_side_detail")):
        p=im.crop((e[i]+4,655,e[i+1]-4,803));p.save(OUT/(n+".png"));pics.append((n,p))
    (out/"manifest.json").write_text(json.dumps(manifest,indent=2))
    review_grid(pics,OUT/"hair_input_review.jpg")
    report={"status":"REVIEW_ONLY","native_resolution_gate":"FAIL","source_sha256":hashlib.sha256(ref.read_bytes()).hexdigest(),"source":str(ref),"original":str(src),"original_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"views":records,"part_masks_are_inferred":True,"independent_part_panels_registered":False,"identity_and_style_match":False,"limitations":["Original reference has gathered bun, new dedicated source shows longer rear hair and different fringe/ribbon.","Independent framing and low native resolution; estimated alignment only.","No release or deployment."]}
    (OUT/"input_audit.json").write_text(json.dumps(report,indent=2))
    with open(os.environ["GITHUB_ENV"],"a") as f:f.write("ORIGINAL_FACE_SHEET="+str(src)+"\nFACE_SHEET="+str(ROOT/"face_sheet.png")+"\n")
def register(data,views,output,montage):
    # Map new crop crown to the fitted bald skull; use upper source contour,
    # not full hairstyle height (which differs from original).
    out=Path(os.environ["FACE_SHEET"]).parent/"hair_only";cfg=json.loads((out/"manifest.json").read_text())
    result=[];records={};pics=[]
    for hd in data:
        n=hd["name"];v=views[n];p=Image.open(out/cfg["views"][n]["image"]).convert("RGBA")
        a=np.array(p);m=a[:,:,3]>127;yy,xx=np.nonzero(m)
        y0=int(yy.min());height=int(yy.max()-y0+1)
        ylo=y0+int(height*.12);yhi=y0+int(height*.29)
        spans=[];centers=[]
        for row in m[ylo:yhi]:
            ix=np.flatnonzero(row)
            if len(ix)>5:spans.append(ix[-1]-ix[0]+1);centers.append((ix[-1]+ix[0])/2)
        assert spans,n+" no crown span"
        width=float(np.median(spans));center=float(np.median(centers))
        # Native bald-head coordinates: measured upper cranial width (excluding lower jaw).
        target_width=float(np.median(v["q"]["radius"][145:300])*2)
        sc=target_width*1.09/width
        off=np.array([v["cx"]-center*sc,v["q"]["top"]-.025*v["h"]-y0*sc])
        assert np.isfinite(sc) and sc>0,n+" registration failed"
        rgb=a[:,:,:3].copy();rgb[~m]=[32,32,35]
        q=dict(hd,rgb=rgb,mask=m,scale=sc,offset=off,registration="P389 estimated crown-to-bald scale",error=None)
        result.append(q)
        k=v["h"]/400;af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]-k*50-off[1])/sc)
        bald=Image.fromarray(v["q"]["rgb"]).transform((512,512),Image.Transform.AFFINE,(k,0,v["cx"]-k*256,0,k,v["q"]["top"]-k*50),Image.Resampling.BICUBIC)
        hair=p.transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.BICUBIC)
        base=bald.convert("RGBA");base.alpha_composite(hair);pics.extend([(bald,n+" bald"),(base,n+" estimated overlay")])
        records[n]={"scale":float(sc),"offset":off.tolist(),"source_crown_width":width,"target_bald_width":target_width,"estimated":True}
    (output/"p389_registration.json").write_text(json.dumps(records,indent=2));montage(pics,"p389_registration_review.jpg",cols=4,cell=320)
    assert len(result)>=3,"too few registered hair views"
    return result
if __name__=="__main__":prepare()
