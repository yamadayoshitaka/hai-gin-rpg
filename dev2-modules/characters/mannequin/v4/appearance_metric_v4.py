"""Actual unblended RGB/SSIM/gradient regression evidence.
One fixed-IPD similarity alignment (no local image warp, no color normalization).
Scores are diagnostic image agreement, not calibrated identity/realism approval.
"""
import numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import gaussian_filter,sobel,binary_dilation
SIZE=384;IPD=112.;ORIGIN=np.array([192.,150.])
def canonical(reference,render,ref,alignment):
    a=np.array([(np.asarray(ref[k])+ref[l])/2 for k,l in
                (("left_eye_inner","left_eye_outer"),("right_eye_inner","right_eye_outer"))])
    center=a.mean(0);axis=a[1]-a[0];ipd=float(np.linalg.norm(axis))
    if ipd<24:raise ValueError("Reference IPD too small")
    basis=np.array([axis/ipd,[-axis[1]/ipd,axis[0]/ipd]]).T
    A=basis*ipd/IPD;t=center-A@ORIGIN
    inv=np.asarray(alignment["rotation"])/float(alignment["scale"])
    B=inv@A;u=np.asarray(alignment["source_center"])+inv@(t-np.asarray(alignment["target_center"]))
    def transform(path,M,v):
        with Image.open(path) as im:
            rgb=im.convert("RGB")
            coeff=tuple(np.column_stack((M,v)).ravel())
            x=np.asarray(rgb.transform((SIZE,SIZE),Image.Transform.AFFINE,coeff,Image.Resampling.BICUBIC),np.float32)/255.
            valid=np.array(Image.new("L",rgb.size,255).transform((SIZE,SIZE),Image.Transform.AFFINE,coeff,Image.Resampling.NEAREST))>0
            return x,valid
    x,v1=transform(reference,A,t);y,v2=transform(render,B,u)
    def point(p):return ORIGIN+(np.asarray(p)-center)@basis*IPD/ipd
    return x,y,v1,v2,point

def polygon(points):
    im=Image.new("L",(SIZE,SIZE));ImageDraw.Draw(im).polygon([tuple(map(float,p)) for p in points],fill=255)
    return np.array(im)>0
def line_mask(points,width):
    im=Image.new("L",(SIZE,SIZE));ImageDraw.Draw(im).line([tuple(map(float,p)) for p in points],fill=255,width=width,joint="curve")
    return np.array(im)>0
def rect(points,pad=(.07,.07)):
    p=np.asarray(points);lo=p.min(0)-np.asarray(pad)*IPD;hi=p.max(0)+np.asarray(pad)*IPD
    return polygon([lo,[hi[0],lo[1]],hi,[lo[0],hi[1]]])
def ellipse(c,rx,ry):
    x,y=c;im=Image.new("L",(SIZE,SIZE));ImageDraw.Draw(im).ellipse((x-rx,y-ry,x+rx,y+ry),fill=255)
    return np.array(im)>0

def rgb_luma(a):return a@np.array([.2126,.7152,.0722],np.float32)
def local_ssim(x,y):
    # Standard SSIM map with local Gaussian moments; same fixed pixel grid.
    g=lambda a:gaussian_filter(a,1.5)
    a,b=g(x),g(y);va=np.maximum(g(x*x)-a*a,0);vb=np.maximum(g(y*y)-b*b,0)
    cov=g(x*y)-a*b
    return np.clip((2*a*b+.01**2)*(2*cov+.03**2)/((a*a+b*b+.01**2)*(va+vb+.03**2)),-1,1)
def gradient(a):
    return np.stack((sobel(a,axis=0)/8,sobel(a,axis=1)/8),axis=-1)
def measure(a,b,m,ssim,ga,gb,valid,colors=None):
    total=int(m.sum());m=m&valid;n=int(m.sum())
    if total<40 or n<40 or n/total<.85:return {"state":"unobservable","pixels":n,"requested_pixels":total}
    rgb=float(np.abs(a[m]-b[m]).mean());sim=float(ssim[m].mean())
    grad=float(np.linalg.norm(ga[m]-gb[m],axis=1).mean())
    denom=float((np.linalg.norm(ga[m],axis=1)+np.linalg.norm(gb[m],axis=1)).mean())
    edge=max(0.,1.-grad/max(denom,.015))
    # Average RGB, structural and gradient evidence; raw components retained.
    score=float(.30*(1-rgb)+.45*max(0.,sim)+.25*edge)
    ma,mb=(m,m) if colors is None else colors
    ma=ma&valid;mb=mb&valid
    if ma.sum()<20 or mb.sum()<20:ma=mb=m
    med=lambda z,s:np.median(z[s],axis=0).astype(float).tolist()
    return {"state":"measured","pixels":n,"coverage":n/total,"rgb_mae":rgb,"ssim":sim,
            "gradient_error":grad,"gradient_agreement":edge,"score":score,
            "reference_rgb_median":med(a,ma),"render_rgb_median":med(b,mb)}

def appearance_metric(reference,render,ref,alignment,dense,detailed=False):
    a,b,va,vb,p=canonical(reference,render,ref,alignment);valid=va&vb
    ap=rgb_luma(a);bp=rgb_luma(b);ss=local_ssim(ap,bp);ga,gb=gradient(ap),gradient(bp)
    d={int(k):p(v) for k,v in dense.items()};rp={k:p(v) for k,v in ref.items()}
    def pts(ids):return [d[i] for i in ids]
    eyes={s:ids for s,ids in (("L",(33,160,158,133,153,144)),("R",(362,385,387,263,373,380)))}
    masks={};colors={}
    for s,ids in eyes.items():
        pl=pts(ids);masks["eye_"+s]=rect(pl,(.08,.065))
        masks["lash_"+s]=line_mask(pl+[pl[0]],8)
        p0,p1=pl[0],pl[3];c=(p0+p1)/2;w=np.linalg.norm(p0-p1)
        masks["iris_"+s]=ellipse(c,max(4,w*.23),max(3,w*.18)) & polygon(pl)
        brow_rect=np.asarray(pl)-[0,.20*IPD];masks["brow_"+s]=rect(brow_rect,(.06,.08))
    nose=pts((168,6,197,195,5,4,1,2,98,97,326,327));masks["nose"]=rect(nose,(.09,.08))
    lip=pts((61,40,37,0,267,270,291,321,314,17,84,91));masks["mouth"]=rect(lip,(.09,.065))
    masks["lip"]=polygon(lip)
    detail_groups={}
    if detailed:
        # Anatomical sides here are explicit; legacy eye_L/eye_R retain
        # their historical image-side convention for comparable receipts.
        groups={
          "tearbag_anatomical_R":(145,153,154,155,144,163),
          "tearbag_anatomical_L":(374,380,381,382,373,390),
          "nose_bridge":(168,6,197,195,5,4),
          "nose_ala_R":(98,97,2),"nose_ala_L":(327,326,2),
          "lip_upper":(61,185,40,39,37,0,267,269,270,409,291,308,415,310,311,312,13,82,81,80,191,78),
          "lip_lower":(61,146,91,181,84,17,314,405,321,375,291,308,324,318,402,317,14,87,178,88,95,78),
          "brow_anatomical_R":(70,63,105,66,107,55,65,52,53,46),
          "brow_anatomical_L":(300,293,334,296,336,285,295,282,283,276)}
        for key,indices in groups.items():
            if not all(i in d for i in indices):continue
            q=np.asarray(pts(indices))
            if key.startswith("tearbag"):masks[key]=line_mask(q[np.argsort(q[:,0])]+[0,.043*IPD],7)
            elif key=="nose_bridge":masks[key]=line_mask(q,11)
            elif key.startswith("nose_ala"):masks[key]=rect(q,(.045,.035))
            elif key.startswith("lip_"):masks[key]=polygon(q)
            else:masks[key]=polygon(q)
        detail_groups={"eyes":("tearbag_anatomical_R","tearbag_anatomical_L"),"nose":("nose_bridge","nose_ala_R","nose_ala_L"),"mouth":("lip_upper","lip_lower"),"brows":("brow_anatomical_R","brow_anatomical_L")}
    jaw=pts((234,93,132,58,172,136,150,149,176,148,152,377,400,378,379,365,397,288,361,323,454))
    masks["contour"]=line_mask(jaw,15)
    # Cheek patches lie between the reference eyes, nose and outer jaw.
    skin=np.zeros((SIZE,SIZE),bool)
    for s in ("L","R"):
        pl=np.asarray(pts(eyes[s]));c=pl.mean(0)+[0,.46*IPD]
        skin|=ellipse(c,.245*IPD,.30*IPD)
    skin&=~binary_dilation(masks["nose"]|masks["mouth"]|masks["eye_L"]|masks["eye_R"],iterations=3)
    masks["skin"]=skin
    # Hair observation is conservative: visible light/low-chroma strands in a
    # bounded head ROI outside the central face. Dark/colored hair is not
    # silently labeled as observed by this heuristic.
    yy,xx=np.mgrid[:SIZE,:SIZE];X=(xx-ORIGIN[0])/IPD;Y=(yy-ORIGIN[1])/IPD
    centerface=polygon(jaw+[[ORIGIN[0]+.70*IPD,ORIGIN[1]-.08*IPD],[ORIGIN[0]-.70*IPD,ORIGIN[1]-.08*IPD]])
    hairroi=(abs(X)<1.50)&(Y>-1.30)&(Y<1.80)&~centerface
    def hair(z,lum,v):
        chrom=(np.max(z,axis=-1)-np.min(z,axis=-1))/np.maximum(np.max(z,axis=-1),.01)
        return hairroi&v&(lum>.20)&(chrom<.29)
    ha,hb=hair(a,ap,va),hair(b,bp,vb);hair_observed=ha.sum()>300
    if hair_observed:
        masks["hair"]=ha|hb;colors["hair"]=(ha,hb)
    # Lips, iris and lashes are local image patches, not segmentation of their
    # intrinsic albedo. Raw appearance differences include lighting.
    regions={k:measure(a,b,m,ss,ga,gb,valid,colors.get(k)) for k,m in masks.items()}
    if hair_observed:
        h=regions["hair"]
        iou=float((ha&hb).sum()/max(1,(ha|hb).sum()));h["silhouette_iou_proxy"]=iou
        if h["state"]=="measured":h["score"]=float(.80*h["score"]+.20*iou)
    else:regions["hair"]={"state":"unobservable","reason":"light neutral hair mask not reliably observed"}
    groups={"eyes":("eye_L","eye_R","iris_L","iris_R","lash_L","lash_R"),"nose":("nose",),
            "mouth":("mouth","lip"),"contour":("contour",),"skin":("skin",),
            "brows":("brow_L","brow_R"),"hair":("hair",)}
    scores={};missing=[]
    legacy_scores={}
    for k,parts in groups.items():
        values=[regions[n]["score"] for n in parts if regions[n]["state"]=="measured"]
        if len(values)==len(parts):legacy_scores[k]=min(values)
    if detailed:
        for k,v in detail_groups.items():groups[k]=groups[k]+tuple(v)
    for k,parts in groups.items():
        measured=[regions[n]["score"] for n in parts if n in regions and regions[n]["state"]=="measured"]
        if measured and len(measured)==len(parts):scores[k]=min(measured)
        else:missing.append(k)
    mandatory=("eyes","nose","mouth","contour","skin","brows")
    # Missing local masks in a detailed mode block approval; they must not
    # crash an otherwise measurable baseline. Preserve legacy proxy for comparison.
    if not all(k in legacy_scores for k in mandatory):raise ValueError("Required pixel region unobservable: "+str(missing))
    for k in mandatory:
        if k not in scores:scores[k]=0. if detailed else legacy_scores[k]
    return {"method":"unaltered RGB, Gaussian SSIM and gradient, fixed IPD; translucent overlay prohibited",
            "score":float(min(scores.values())),"group_scores":scores,"regions":regions,
            "unobservable_groups":missing,"hair_heuristic_scope":"visible light neutral hair only",
            "lpips":{"state":"not_available","reason":"no validated local perceptual weights"},
            "calibrated":False,"approved":False,"detailed_mode":bool(detailed),"legacy_proxy_score":float(min(legacy_scores.values()))}

def color_proposal(metric,best,defs):
    regions=metric["appearance"]["regions"]
    # Render-domain RGB median ratio is only an initial guess; rerender and
    # measure every proposal. Never copy reference pixels to texture.
    out=dict(best);keys=[]
    targets={"skin":"skin","lip":"lip","hair":"hair","brow":"brow_L","lash":"lash_L"}
    def lin(x):
        x=np.asarray(x);return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)
    for name,m in targets.items():
        r=regions.get(m,{})
        if r.get("state")!="measured":continue
        ratio=(np.maximum(lin(r["reference_rgb_median"]),.025)/np.maximum(lin(r["render_rgb_median"]),.025))**.40
        for ch,v in zip(("red","green","blue"),ratio):
            k="appearance_"+name+"_"+ch
            if k not in defs:continue
            d=defs[k];val=round(float(np.clip(best.get(k,d["default"])*v,d["min"],d["max"])),5)
            if abs(val-best.get(k,d["default"]))>.025:out[k]=val;keys.append(k)
    return out if keys else None
