"""P360 independent image-only experiment, run inside Blender. No mesh, no external image generation."""
import bpy, json, hashlib, math, traceback, os
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from PIL import Image, ImageDraw, ImageOps
SRC=Path(os.environ["FACE_SHEET"])
OUT=Path("work/p360");OUT.mkdir(parents=True,exist_ok=True)
A={"experiment":"P360","input":str(SRC),"status":"failure","stages":{},"releaseApproved":False,"mesh_generated":False,"image_generation_api_calls":0}
def save():
    (OUT/"audit.json").write_text(json.dumps(A,indent=2,ensure_ascii=False))
def stage(n):
    A["stages"][n]="done";save()
NAMES=("front","left45","left90","back","right90","right45")
# Source labels retained; both last obliques actually face toward image left.
ANGLES={"front":0,"left45":45,"left90":90,"back":180,"right90":270}
def cells():
    q={"identity":(0,0,377,548)}
    for prefix,edges,y0,y1 in (("hair",[378,567,761,958,1150,1346,1536],34,270),("bald",[379,506,623,736,850,963,1073],340,494)):
        for i,n in enumerate(NAMES):q[prefix+"_"+n]=(edges[i]+2,y0,edges[i+1]-2,y1)
    for i,n in enumerate(("joy","anger","sadness","fun","surprise","confusion","shy","resolve")):
        e=[1076,1190,1307,1424,1536];y0,y1=(340,483) if i<4 else (514,659);j=i%4
        q["expr_"+n]=(e[j]+2,y0,e[j+1]-2,y1)
    e=[379,526,660,798,932,1073]
    for i,n in enumerate("AIUEO"):q["viseme_"+n]=(e[i]+2,565,e[i+1]-2,689)
    e=[4,121,232,339,440]
    for i,n in enumerate(("eye","eyelid","ear","nose","lips","mouth","braid","ornament")):
        j=i%4;y0,y1=(763,864) if i<4 else (895,988)
        q["detail_"+n]=(e[j]+2,y0,e[j+1]-2,y1)
    assert len(q)==34
    return q
def montage(items,path,cols=6,cell=340):
    im=Image.new("RGB",(cols*cell,((len(items)+cols-1)//cols)*(cell+26)),(38,38,41));d=ImageDraw.Draw(im)
    for i,(img,label) in enumerate(items):
        x=i%cols*cell;y=i//cols*(cell+26)
        p=ImageOps.contain(img.convert("RGB"),(cell-8,cell-8))
        im.paste(p,(x+(cell-p.width)//2,y+(cell-p.height)//2));d.text((x+6,y+cell+4),label,fill="white")
    im.save(path,quality=95)
def mask_image(rgb,kind):
    x=np.asarray(rgb,dtype=np.float32);h,w=x.shape[:2]
    # Background is a dark neutral gray in this fixed sheet. Use color distance
    # to side margins and conservative skin/hair chroma, never a new source image.
    margins=np.concatenate((x[:max(3,h//2),:3].reshape(-1,3),x[:max(3,h//2),-3:].reshape(-1,3)))
    bg=np.median(margins,axis=0)
    chroma=x[:,:,0]-x[:,:,2]
    diff=np.linalg.norm(x-bg,axis=2)
    m=(diff>32)&((chroma>9)|(x.mean(axis=2)>105)|(x.mean(axis=2)<43))
    if kind=="bald":m=(chroma>15)&((x[:,:,0]-x[:,:,1])>4)&(x[:,:,0]>83)
    m=ndi.binary_fill_holes(ndi.binary_closing(m,iterations=1))
    lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0
    if len(cnt)<2 or cnt.max()<m.size*.08:raise ValueError("foreground mask insufficient")
    return lab==cnt.argmax()
def prepare(img,kind):
    rgb=np.asarray(img.convert("RGB"))
    m=mask_image(rgb,kind);yy,xx=np.nonzero(m)
    top,bottom=int(yy.min()),int(yy.max())
    # Hair reference contains armor: retain full raw crop in aligned sheet,
    # but limit the strip to the head/upper neck region.
    if kind=="hair":bottom=min(bottom,round(rgb.shape[0]*.84))
    if bottom-top<40:raise ValueError("invalid head height")
    # Register same relative head height and a smooth row-wise width.
    H=1024;y=np.linspace(top,bottom,H)
    left=[];right=[]
    for row in range(top,bottom+1):
        xs=np.flatnonzero(m[row])
        left.append(float(xs.min()) if len(xs) else np.nan)
        right.append(float(xs.max()) if len(xs) else np.nan)
    left=np.asarray(left);right=np.asarray(right);valid=np.isfinite(left)&np.isfinite(right)
    if valid.sum()<20:raise ValueError("not enough source rows")
    t=np.arange(len(left));l=np.interp(t,t[valid],left[valid]);r=np.interp(t,t[valid],right[valid])
    l=ndi.gaussian_filter1d(l,2);r=ndi.gaussian_filter1d(r,2)
    center=np.interp(y,top+t,(l+r)/2);radius=np.maximum(1,np.interp(y,top+t,(r-l)/2))
    return {"rgb":rgb,"mask":m,"top":top,"bottom":bottom,"center":center,"radius":radius,"rows":y}
def aligned(q):
    # Isotropic scale, use midpoint of cranial region as anchor, no warping in review.
    rgb=q["rgb"];top=q["top"];bottom=q["bottom"]
    scale=900/max(1,bottom-top+1);cx=float(np.median(q["center"][150:360]))
    im=Image.fromarray(rgb).resize((round(rgb.shape[1]*scale),round(rgb.shape[0]*scale)),Image.Resampling.LANCZOS)
    out=Image.new("RGB",(1024,1024),(38,38,41));out.paste(im,(round(512-cx*scale),round(60-top*scale)))
    return out
def strip(prepared,kind):
    # This is a 2D angular mosaic (cylindrical proxy), NOT measured 3D UV.
    W,H=4096,1024;theta=np.arange(W,dtype=float)*360/W
    rgb=np.zeros((H,W,3),np.float32);weight=np.zeros((H,W),np.float32)
    primary=np.full((H,W),-1,np.int8);best=np.zeros((H,W),np.float32)
    counts={}
    # Do not silently treat mislabeled right45 as an independent opposite view.
    for idx,(name,angle) in enumerate(ANGLES.items()):
        q=prepared[name];d=(theta-angle+180)%360-180;sel=np.abs(d)<89.5
        ids=np.flatnonzero(sel);radian=np.deg2rad(d[sel])
        x=q["center"][:,None]+q["radius"][:,None]*np.sin(radian)[None,:]*.96
        y=np.broadcast_to(q["rows"][:,None],x.shape)
        m=ndi.map_coordinates(q["mask"].astype(np.float32),[y,x],order=1,mode="constant",cval=0)
        w=(np.cos(radian)[None,:]**6)*np.clip((m-.15)/.65,0,1)
        val=np.stack([ndi.map_coordinates(q["rgb"][:,:,k].astype(np.float32),[y,x],order=1,mode="nearest") for k in range(3)],axis=-1)
        rgb[:,ids]+=val*w[:,:,None];weight[:,ids]+=w
        old=best[:,ids];win=w>old;primary[:,ids]=np.where(win,idx,primary[:,ids]);best[:,ids]=np.maximum(old,w)
        counts[name]=int((w>.01).sum())
    valid=weight>.0001;rgb[valid]/=weight[valid,None]
    rgb[~valid]=[38,38,41]
    out=Image.fromarray(np.uint8(np.clip(rgb,0,255)))
    out.save(OUT/(kind+"_360_strip.png"))
    out.save(OUT/(kind+"_360_strip.jpg"),quality=96)
    # Confidence map and per-angle source ownership: no hidden gap filling.
    palette=np.array([[38,38,41],[92,170,210],[106,190,120],[236,160,66],[182,120,205],[205,100,125]],np.uint8)
    Image.fromarray(palette[(primary+1).astype(int)]).save(OUT/(kind+"_360_source_map.png"))
    Image.fromarray(np.uint8(np.clip(best*255,0,255))).save(OUT/(kind+"_360_confidence.png"))
    review=Image.new("RGB",(2048,560),(30,30,33));review.paste(out.resize((2048,512),Image.Resampling.LANCZOS),(0,0));draw=ImageDraw.Draw(review)
    for ang in range(0,360,45):
        x=int(ang/360*2048);draw.line((x,512,x,526),fill="white");draw.text((x+4,532),str(ang)+" deg",fill="white")
    review.save(OUT/(kind+"_360_review.jpg"),quality=95)
    return {"size":[W,H],"method":"row-registered 2D cylindrical angular blending; no mesh","observed_labels":list(ANGLES),"excluded_labels":{"right45":"source visually faces same side as left45; not an opposite observation"},"covered_fraction":float(valid.mean()),"source_pixel_contributions":counts,"inferred_between_views":True,"not_validated_uv":True}
def main():
    assert bpy.app.background
    assert SRC.is_file(),"missing integrated original"
    im=Image.open(SRC).convert("RGB");assert abs(im.width/im.height-1.5)<.015,"34-cell template aspect ratio required"
    A.update(source_size=list(im.size),source_sha256=hashlib.sha256(SRC.read_bytes()).hexdigest(),blender_version=bpy.app.version_string);stage("input")
    native=OUT/"native";native.mkdir(exist_ok=True);q={}
    for name,box in cells().items():
        scaled=(round(box[0]*im.width/1536),round(box[1]*im.height/1024),round(box[2]*im.width/1536),round(box[3]*im.height/1024))
        p=im.crop(scaled);p.save(native/(name+".png"));q[name]=p
    montage([(v,n) for n,v in q.items()],OUT/"split_review.jpg",cols=6,cell=200)
    A["cells"]={n:list(v.size) for n,v in q.items()};stage("split_34")
    # Explicitly use Blender image datablocks to load the exact split source images.
    for kind in ("bald","hair"):
        prepared={}
        for n in NAMES:
            loaded=bpy.data.images.load(str((native/(kind+"_"+n+".png")).resolve()),check_existing=False)
            assert tuple(loaded.size)==q[kind+"_"+n].size
            prepared[n]=prepare(q[kind+"_"+n],kind)
        montage([(q[kind+"_"+n],n+" (raw label)") for n in NAMES],OUT/(kind+"_raw_order.jpg"))
        montage([(aligned(prepared[n]),n+(" (suspect angle)" if n=="right45" else "")) for n in NAMES],OUT/(kind+"_aligned.jpg"))
        stage(kind+"_aligned")
        A[kind+"_360"]=strip(prepared,kind);stage(kind+"_360")
    A.update(status="image_experiment_complete",image_processing_complete=True,quality_pass=False,notes=["Only integrated input used; no generated reference substituted.","4K-wide strip is resampled, not 4K native detail.","Angular interpolation is approximate; no true UV atlas or 3D validation."])
    save()
try:main()
except Exception as exc:
    A["error"]=str(exc);save();traceback.print_exc();raise
