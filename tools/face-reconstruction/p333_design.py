"""P333: source-aligned design sheet. Depth is estimated, never measured ground truth.
No new image API or donor mesh. Each original reference has RGB, topology/path guide and depth.
"""
from pathlib import Path
import json,math,hashlib
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from scipy import ndimage as ndi

O=Path("work/p321")
NAMES=["front","left90","back","right90","left45","right45"]
ANGLES=[0,90,180,270,45,20]
# Pixel landmarks traced from the existing native 123x154 frontal image.
FRONT={"eye_L":[45,64],"eye_R":[82,64],"nose":[65,85],"lip":[65,101],"mouth_L":[54,101],"mouth_R":[77,101],"brow_L":[44,56],"brow_R":[83,56],"chin":[65,117]}
# Normalized, hand-inspected path guides. These are design curves, not solved 3D topology.
# Bald views: facial loops, contour and jaw/neck flow. Hair views: scalp flow and braided bun.
HEAD_PATHS={
"front":[[(.26,.42),(.36,.37),(.47,.42),(.36,.47),(.26,.42)],[(.54,.42),(.67,.37),(.78,.42),(.67,.47),(.54,.42)],[(.49,.42),(.45,.54),(.53,.59),(.60,.54),(.49,.42)],[(.35,.65),(.52,.61),(.68,.65),(.52,.70),(.35,.65)],[(.22,.48),(.30,.66),(.52,.78),(.73,.66),(.81,.48)],[(.52,.06),(.52,.29),(.52,.55),(.52,.78)]],
"left90":[[(.30,.36),(.19,.42),(.29,.48)],[(.19,.42),(.08,.56),(.17,.61),(.13,.66),(.25,.76)],[(.48,.43),(.65,.40),(.70,.51),(.60,.59),(.48,.43)],[(.23,.76),(.46,.75),(.68,.62),(.82,.44)],[(.38,.08),(.58,.18),(.70,.36),(.68,.62),(.62,.96)]],
"back":[[(.15,.43),(.23,.63),(.34,.77),(.33,.98)],[(.84,.43),(.76,.63),(.66,.77),(.67,.98)],[(.50,.06),(.50,.30),(.50,.58),(.50,.98)],[(.18,.46),(.50,.55),(.82,.46)]],
"right90":[[(.70,.36),(.81,.42),(.71,.48)],[(.81,.42),(.92,.56),(.83,.61),(.87,.66),(.75,.76)],[(.52,.43),(.35,.40),(.30,.51),(.40,.59),(.52,.43)],[(.77,.76),(.54,.75),(.32,.62),(.18,.44)],[(.62,.08),(.42,.18),(.30,.36),(.32,.62),(.38,.96)]],
"left45":[[(.14,.42),(.22,.38),(.29,.43),(.22,.47),(.14,.42)],[(.31,.43),(.44,.38),(.56,.43),(.44,.48),(.31,.43)],[(.28,.43),(.18,.56),(.27,.61)],[(.17,.65),(.30,.62),(.44,.65),(.31,.70),(.17,.65)],[(.17,.48),(.18,.66),(.36,.78),(.68,.63)],[(.73,.42),(.83,.41),(.86,.53),(.75,.58)]],
"right45":[[(.24,.42),(.34,.38),(.43,.43),(.34,.47),(.24,.42)],[(.48,.43),(.61,.38),(.72,.43),(.61,.48),(.48,.43)],[(.46,.43),(.40,.56),(.49,.61)],[(.32,.65),(.49,.62),(.64,.65),(.49,.70),(.32,.65)],[(.21,.48),(.26,.66),(.49,.78),(.79,.63)],[(.77,.42),(.88,.41),(.89,.53),(.78,.58)]]}
HAIR_POLYS={
"front":[(.19,.82),(.16,.49),(.17,.26),(.26,.09),(.42,.015),(.57,.015),(.75,.08),(.87,.26),(.83,.53),(.79,.86),(.70,.93),(.69,.56),(.72,.43),(.66,.30),(.53,.18),(.43,.26),(.35,.43),(.33,.60),(.30,.90)],
"back":[(.18,.93),(.16,.57),(.11,.34),(.17,.16),(.32,.045),(.55,.008),(.77,.08),(.88,.25),(.87,.49),(.74,.64),(.76,.91),(.67,.90),(.63,.60),(.40,.60),(.30,.91)],
"left90":[(.18,.86),(.20,.57),(.13,.36),(.20,.19),(.36,.035),(.61,.015),(.82,.11),(.94,.28),(.93,.48),(.79,.59),(.58,.59),(.52,.47),(.43,.39),(.33,.30),(.28,.51),(.30,.85)],
"right90":[(.83,.88),(.80,.57),(.88,.36),(.80,.19),(.64,.035),(.39,.015),(.18,.11),(.06,.28),(.07,.48),(.21,.59),(.42,.59),(.48,.47),(.57,.39),(.67,.30),(.72,.51),(.70,.85)],
"left45":[(.20,.88),(.17,.50),(.18,.27),(.28,.09),(.43,.02),(.65,.03),(.82,.16),(.87,.36),(.82,.55),(.69,.64),(.70,.89),(.61,.86),(.56,.58),(.50,.43),(.39,.21),(.29,.44),(.29,.88)],
"right45":[(.20,.88),(.17,.50),(.18,.27),(.28,.09),(.43,.02),(.65,.03),(.82,.16),(.87,.36),(.82,.55),(.69,.64),(.70,.89),(.61,.86),(.56,.58),(.50,.43),(.39,.21),(.29,.44),(.29,.88)]}
DETAIL={
"eye":[[(.10,.59),(.30,.38),(.55,.33),(.79,.42),(.90,.58),(.67,.70),(.35,.70),(.10,.59)],[(.38,.46),(.55,.36),(.72,.46),(.72,.64),(.55,.73),(.38,.64),(.38,.46)]],
"eyelid":[[(.12,.56),(.32,.61),(.55,.61),(.78,.54),(.90,.48)],[(.15,.47),(.35,.39),(.60,.40),(.82,.46)]],
"ear":[[(.26,.84),(.22,.50),(.34,.18),(.65,.08),(.82,.28),(.72,.57),(.59,.78),(.40,.89),(.26,.84)],[(.40,.65),(.39,.37),(.58,.24),(.67,.39),(.53,.54),(.40,.65)]],
"nose":[[(.50,.05),(.46,.38),(.29,.70),(.23,.79),(.50,.89),(.78,.79),(.71,.70),(.54,.38),(.50,.05)],[(.22,.76),(.40,.79),(.50,.74),(.62,.79),(.79,.76)]],
"lips":[[(.08,.46),(.30,.36),(.44,.28),(.51,.34),(.59,.28),(.75,.36),(.91,.46),(.70,.59),(.52,.65),(.30,.59),(.08,.46)],[(.08,.46),(.34,.47),(.51,.50),(.69,.47),(.91,.46)]],
"mouth":[[(.08,.48),(.25,.29),(.50,.24),(.75,.29),(.91,.48),(.75,.68),(.50,.73),(.25,.68),(.08,.48)],[(.17,.42),(.50,.44),(.83,.42)],[(.18,.59),(.50,.64),(.82,.59)]],
"braid":[[(.15,.02),(.35,.21),(.20,.36),(.45,.55),(.32,.68),(.59,.90)],[(.36,.02),(.56,.23),(.41,.38),(.65,.56),(.52,.73),(.79,.95)],[(.57,.02),(.76,.23),(.63,.40),(.84,.59),(.72,.76),(.97,.95)]],
"ornament":[[(.52,.08),(.65,.31),(.52,.49),(.39,.31),(.52,.08)],[(.52,.49),(.52,.70),(.64,.85),(.52,.98),(.40,.85),(.52,.70)],[(.10,.19),(.39,.31),(.10,.46)],[(.91,.19),(.65,.31),(.91,.46)]]}
def segment(im):
    v=np.asarray(im).astype(float);m=(v[:,:,0]-v[:,:,2]>15)&(v[:,:,0]-v[:,:,1]>4)&(v[:,:,0]>83)
    m=ndi.binary_fill_holes(ndi.binary_closing(m,iterations=1));lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0
    if cnt.max()<m.size*.15:raise ValueError("invalid head segmentation")
    return lab==cnt.argmax()
def calibration(im):
    m=segment(im);yy,xx=np.where(m);top=float(yy.min());bottom=float(yy.max());ppu=(bottom-top+1)/2
    centres=[]
    for j in range(int(top+.13*(bottom-top)),int(top+.29*(bottom-top))):
        x=np.flatnonzero(m[j])
        if len(x):centres.append((x[0]+x[-1])/2)
    cx=float(np.median(centres)) if centres else float(np.median(xx))
    lo=np.full(len(m),np.nan);hi=lo.copy()
    for j in range(len(m)):
        x=np.flatnonzero(m[j])
        if len(x):lo[j]=(x[0]-.5-cx)/ppu;hi[j]=(x[-1]+.5-cx)/ppu
    return m,top,ppu,cx,lo,hi
def hull_depth(c,allc):
    m,top,ppu,cx,_,_,angle=c;h,w=m.shape
    a=math.radians(angle);right=np.array([math.cos(a),math.sin(a)]);cam=np.array([math.sin(a),-math.cos(a)])
    yy,xx=np.mgrid[:h,:w];z=2-(yy-top+.5)/ppu;u=(xx-cx)/ppu
    low=np.full((h,w),-1.5);high=np.full((h,w),1.5);valid=m.copy()
    for om,ot,op,oc,lo,hi,oa in allc:
        b=math.radians(oa);r=np.array([math.cos(b),math.sin(b)])
        row=np.rint(ot+op*(2-z)-.5).astype(int).clip(0,len(lo)-1);l=lo[row];q=hi[row]
        k=float(cam@r);d=u*float(right@r);valid&=np.isfinite(l)&np.isfinite(q)
        if abs(k)<1e-7:
            valid&=(d>=l-.06)&(d<=q+.06);continue
        x=(l-d)/k;y=(q-d)/k;low=np.maximum(low,np.minimum(x,y));high=np.minimum(high,np.maximum(x,y))
    valid&=high>=low
    # Smooth only valid estimate, preserving confidence mask.
    v=np.where(valid,high,0);num=ndi.gaussian_filter(v,1.5);den=ndi.gaussian_filter(valid.astype(float),1.5)
    v=np.divide(num,den,out=np.zeros_like(num),where=den>.05)
    return v,valid
def poly_mask(im,points):
    w,h=im.size;mask=Image.new("L",(w,h));ImageDraw.Draw(mask).polygon([(x*(w-1),y*(h-1)) for x,y in points],fill=255)
    return np.asarray(mask)>0
def shape_depth(m):
    # Local design relief only, not a calibrated depth measurement.
    d=ndi.distance_transform_edt(m);return d/max(1.,d.max()),m
def draw_paths(im,paths,mask=None):
    out=im.copy();d=ImageDraw.Draw(out);w,h=im.size
    for path in paths:
        pp=[(x*(w-1),y*(h-1)) for x,y in path];d.line(pp,fill=(35,255,160),width=1)
        for x,y in pp:d.ellipse((x-1.2,y-1.2,x+1.2,y+1.2),fill=(255,180,40))
    if mask is not None:
        edge=mask^ndi.binary_erosion(mask);arr=np.asarray(out).copy();arr[edge]=[255,210,40];out=Image.fromarray(arr)
    return out
def build(out):
    out.mkdir(parents=True,exist_ok=True);images={p.stem:Image.open(p).convert("RGB") for p in (O/"native").glob("*.png")}
    allc=[(*calibration(images["bald_"+n]),a) for n,a in zip(NAMES,ANGLES)]
    # 34 RGB inputs preserved; 20 geometry guides, including all eight closeups.
    records=[];panels=[];maps={}
    for n,c in zip(NAMES,allc):
        name="bald_"+n;im=images[name];dep,valid=hull_depth(c,allc);m=c[0];paths=HEAD_PATHS[n]
        np.savez_compressed(out/(name+"_depth.npz"),depth=dep,valid=valid,top=c[1],ppu=c[2],cx=c[3],angle=c[-1])
        maps[name]={"type":"source_silhouette_hull_depth_estimate","valid_fraction":float(valid.sum()/max(1,m.sum()))}
        panels.append((name,im,draw_paths(im,paths,m),Image.fromarray(np.uint8(np.where(valid,np.clip((dep+1.5)/3,0,1)*254+1,0)))))
    for n in NAMES:
        name="hair_"+n;im=images[name];poly=HAIR_POLYS[n];m=poly_mask(im,poly);dep,valid=shape_depth(m)
        paths=[poly+[poly[0]]]
        if n=="front":paths.extend([[(.50,.06),(.38,.20),(.30,.40),(.27,.67),(.24,.89)],[(.50,.06),(.62,.20),(.70,.40),(.73,.67),(.76,.89)]])
        elif n=="back":paths.extend([[(.22,.16),(.30,.32),(.46,.43),(.60,.36),(.77,.19)],[(.27,.32),(.36,.50),(.54,.56),(.72,.44),(.76,.32)],[(.45,.56),(.50,.80)],[(.57,.56),(.56,.80)]])
        else:paths.extend([[(.35,.08),(.50,.18),(.66,.34),(.77,.45)],[(.29,.17),(.47,.34),(.65,.47),(.75,.56)]])
        maps[name]={"type":"inferred_relative_hair_relief","paths":paths,"mask_polygon":poly}
        panels.append((name,im,draw_paths(im,paths,m),Image.fromarray(np.uint8(np.where(valid,dep*254+1,0)))))
    for n,paths in DETAIL.items():
        name="detail_"+n;im=images[name]
        m=poly_mask(im,paths[0]) if n not in ("braid","eyelid","ornament") else np.ones((im.height,im.width),bool)
        dep,valid=shape_depth(m)
        maps[name]={"type":"inferred_local_relief","paths":paths}
        panels.append((name,im,draw_paths(im,paths,m),Image.fromarray(np.uint8(np.where(valid,dep*254+1,0)))))
    # Exact fixed sheet coordinates: no OCR or uncertain automated splitting.
    T=224;cols=3;rows=math.ceil(len(panels)/cols);sheet=Image.new("RGB",(cols*3*T,rows*(T+24)),(28,28,32));d=ImageDraw.Draw(sheet)
    for i,(n,im,topo,depth) in enumerate(panels):
        x=(i%cols)*3*T;y=(i//cols)*(T+24)
        for j,(pic,kind) in enumerate([(im,"RGB"),(topo,"TOPOLOGY GUIDE"),(depth.convert("RGB"),"EST. DEPTH")]):
            fit=ImageOps.contain(pic,(T-4,T-4),method=Image.Resampling.LANCZOS if j!=2 else Image.Resampling.NEAREST)
            ox=x+j*T+(T-fit.width)//2;oy=y+(T-fit.height)//2;sheet.paste(fit,(ox,oy))
            records.append({"name":n,"kind":kind,"box":[ox,oy,ox+fit.width,oy+fit.height]})
            d.text((x+j*T+4,y+T+3),n+" "+kind,fill="white")
    sheet.save(out/"lucia_design_sheet.png")
    # Explicitly record hand-inspected source feature ratios and inferred geometry controls.
    guide={"version":"P333","source_sha256":hashlib.sha256(Path("assets/face-jobs/lucia/lucia_sheet.png").read_bytes()).hexdigest(),"original_rgb_cells":len(images),"designed_cells":len(panels),"sheet_cells":records,"maps":maps,"front_landmarks":FRONT,"eye_half_native_px":7.6,"eye_open_aspect":.34,"hair_front_eye_centres":[[71,91],[115,91]],"hair_front_paths":{"left":[[89,17],[77,25],[50,82],[43,117]],"right":[[94,17],[110,25],[137,82],[145,118]]},"hairline_samples":[[0,1.79],[30,1.75],[60,1.57],[90,1.42],[120,1.29],[150,1.24],[180,1.24],[210,1.24],[240,1.29],[270,1.42],[300,1.57],[330,1.75],[360,1.79]],"bun_center_z":1.35,"bun_radius":.23,"depth_is_estimated":True,"topology_is_2d_design_not_validated_mesh":True}
    guide["sheet_sha256"]=hashlib.sha256((out/"lucia_design_sheet.png").read_bytes()).hexdigest()
    (out/"guide.json").write_text(json.dumps(guide,indent=2))
def load_design(out):
    g=json.loads((out/"guide.json").read_text());p=out/"lucia_design_sheet.png"
    assert hashlib.sha256(p.read_bytes()).hexdigest()==g["sheet_sha256"]
    with Image.open(p) as im:
        assert len(g["sheet_cells"])==60
        for rec in g["sheet_cells"]:
            box=rec["box"];assert 0<=box[0]<box[2]<=im.width and 0<=box[1]<box[3]<=im.height
    return g
def depth_feedback(v,refs,guide,out):
    # Metric head maps estimated from the 6 input silhouettes before Blender construction.
    delta=np.zeros_like(v);weight=np.zeros(len(v));loss=[]
    for c in refs:
        with np.load(out/("bald_"+c["name"]+"_depth.npz")) as f:
            dep=f["depth"];valid=f["valid"];top=float(f["top"]);ppu=float(f["ppu"]);cx=float(f["cx"])
        h,w=dep.shape;x=cx+ppu*(v@c["right"]);y=top+ppu*(2-v[:,2])-.5
        xx=np.rint(x).astype(int).clip(0,w-1);yy=np.rint(y).astype(int).clip(0,h-1)
        depth=v@c["cam"];zb=np.full((h,w),-np.inf)
        inside=(x>=0)&(x<w)&(y>=0)&(y<h)
        np.maximum.at(zb,(yy[inside],xx[inside]),depth[inside]);zb=ndi.maximum_filter(zb,size=3)
        visible=inside&valid[yy,xx]&(depth>=zb[yy,xx]-.035)
        if not visible.any():continue
        target=ndi.map_coordinates(dep,[y,x],order=1,mode="nearest");err=target-depth
        loss.append(float(np.mean(np.abs(err[visible]))));wt=visible.astype(float)
        delta+=wt[:,None]*np.clip(err,-.025,.025)[:,None]*c["cam"];weight+=wt
    return float(np.mean(loss)) if loss else 1e6,delta/np.maximum(1,weight[:,None])
if __name__=="__main__":build(O/"design");load_design(O/"design");print("P333 design sheet: 20 source cells, 60 RGB/topology/depth panels")
