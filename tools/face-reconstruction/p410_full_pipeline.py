"""P410: source-first boundary review and independent scalp/guide reconstruction.
Lucia trace v1 is manually inspected against the exact P401 original contact
sheet. No old hair vertex coordinates are reused. This is a diagnostic, not
certified segmentation ground truth or a release model.
"""
import bpy, math, os, json, hashlib, runpy, tempfile, subprocess, traceback
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageOps
from scipy import ndimage as ndi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p410");O.mkdir(parents=True,exist_ok=True)
S=Path("work/p386");N=Path("work/p360/native")
A={"status":"in_progress","releaseApproved":False,"quality_pass":False,"target_iou":.95,"manual_trace_is_ground_truth":False,"old_hair_vertices_used":False}
# Coordinates on original_views.jpg from P401, 1500x324. Each box is the
# actual unmasked source crop in the contact sheet (not the P404 overlay).
# Trace visible hair only; ear, cheek, neck, armor and ribbon are excluded.
TRACE={
"front":((34,2,266,298),[
[(145,3),(170,5),(192,15),(211,35),(224,62),(230,87),(231,113),(225,132),(218,145),(215,166),(208,192),(203,228),(201,265),(195,294),(190,290),(194,253),(193,231),(195,210),(196,189),(190,173),(191,151),(190,129),(185,108),(176,88),(165,73),(150,54),(143,53),(128,69),(115,88),(105,108),(100,130),(101,151),(106,178),(103,197),(102,218),(105,244),(107,269),(103,295),(97,295),(99,265),(94,233),(91,208),(86,187),(84,166),(78,143),(72,122),(68,101),(70,76),(78,51),(94,29),(119,12)]],
{"fringe_left":[[(143,35),(144,54),(128,69),(115,88),(105,108),(99,132),(100,152),(104,176),(98,164),(88,142),(87,117),(95,87),(113,55)]],
"fringe_right":[[(148,35),(174,49),(192,77),(204,112),(207,140),(199,166),(191,178),(191,151),(190,129),(185,108),(176,88),(165,73),(150,54)]],
"sideburn_left":[[(86,110),(100,134),(101,153),(106,178),(103,197),(102,218),(105,244),(107,269),(103,295),(97,295),(99,265),(94,233),(91,208),(86,187),(84,166)]],
"sideburn_right":[[(208,113),(215,142),(215,166),(208,192),(203,228),(201,265),(195,294),(190,290),(194,253),(193,231),(195,210),(196,189),(190,173),(191,151)]],
"ribbon":[[(199,171),(207,181),(205,211),(199,216),(197,205)]]}),
"left45":((331,2,569,298),[
[(444,3),(470,4),(494,12),(518,30),(537,52),(550,76),(557,100),(558,123),(549,141),(536,150),(531,168),(520,188),(511,199),(495,201),(488,190),(489,174),(503,154),(513,133),(507,115),(492,105),(475,93),(457,77),(440,64),(426,56),(411,65),(395,83),(384,108),(381,132),(383,151),(388,181),(386,208),(391,243),(391,270),(386,296),(381,295),(385,272),(380,245),(378,210),(371,182),(367,157),(361,135),(356,113),(356,89),(362,67),(375,42),(397,22),(421,7)]],
{"fringe_left":[[(425,40),(426,56),(411,65),(395,83),(384,108),(381,132),(383,151),(388,181),(382,196),(370,171),(361,135),(356,113),(364,78),(389,48)]],
"sideburn_left":[[(368,132),(381,132),(383,151),(388,181),(386,208),(391,243),(391,270),(386,296),(381,295),(385,272),(380,245),(378,210),(371,182),(367,157)]],
"ear_cover":[[(453,56),(481,70),(501,91),(515,117),(513,132),(503,154),(493,170),(487,184),(479,167),(475,142),(468,117),(457,91)]],
"braid":[[(461,13),(491,21),(521,42),(542,71),(551,100),(547,122),(535,141),(522,140),(531,119),(522,94),(511,75),(490,48),(470,31)]],
"bun":[[(528,89),(549,94),(559,113),(553,137),(536,150),(521,144),(526,127)]],
"nape":[[(512,148),(531,151),(529,169),(520,188),(511,199),(495,201),(488,190),(489,174)]],
"ribbon":[[(533,147),(548,155),(551,176),(544,187),(541,208),(535,249),(525,234),(526,196),(519,184),(521,163)]]}),
"left90":((629,2,871,298),[
[(733,3),(763,5),(789,11),(814,25),(838,48),(853,72),(864,97),(870,116),(866,134),(854,150),(836,159),(827,173),(808,186),(785,192),(773,189),(767,176),(779,163),(789,149),(789,134),(782,125),(767,122),(751,115),(738,101),(723,81),(710,60),(698,44),(685,52),(680,73),(680,93),(676,109),(668,111),(663,94),(661,71),(669,46),(688,22),(711,9)],
[(696,47),(711,61),(724,84),(738,110),(746,140),(751,160),(745,183),(735,205),(725,223),(715,244),(701,271),(683,297),(676,297),(688,272),(698,243),(705,217),(711,193),(715,170),(710,147),(701,127),(694,104),(691,79)]],
{"sideburn_left":[[(696,47),(711,61),(724,84),(738,110),(746,140),(751,160),(745,183),(735,205),(725,223),(715,244),(701,271),(683,297),(676,297),(688,272),(698,243),(705,217),(711,193),(715,170),(710,147),(701,127),(694,104),(691,79)]],
"ear_cover":[[(709,48),(732,76),(751,99),(773,118),(789,134),(782,126),(769,126),(755,134),(747,143),(741,129),(730,106)]],
"braid":[[(724,10),(752,12),(782,24),(807,44),(830,70),(848,93),(849,110),(834,126),(820,132),(810,120),(824,105),(817,88),(797,68),(774,44),(748,23)]],
"bun":[[(822,78),(847,82),(865,100),(870,116),(866,134),(854,150),(836,159),(817,150),(810,134),(820,113)]],
"nape":[[(789,147),(809,144),(836,159),(827,173),(808,186),(785,192),(773,189),(767,176)]],
"ribbon":[[(831,151),(845,150),(858,167),(863,190),(855,207),(853,233),(843,253),(835,273),(829,260),(831,229),(825,209),(823,185),(828,172)]]}),
"back":((932,2,1168,298),[
[(1011,3),(1090,3),(1114,16),(1134,40),(1145,68),(1147,96),(1143,119),(1131,139),(1127,163),(1124,188),(1125,220),(1128,250),(1121,276),(1116,264),(1118,239),(1115,215),(1116,188),(1114,171),(1103,182),(1091,195),(1075,198),(1060,185),(1043,185),(1028,199),(1015,193),(999,181),(989,169),(986,188),(987,218),(991,243),(994,264),(991,278),(985,261),(981,240),(977,215),(973,190),(971,162),(967,139),(958,121),(956,98),(960,71),(971,44),(987,19)]],
{"sideburn_left":[[(967,120),(979,130),(989,169),(986,188),(987,218),(991,243),(994,264),(991,278),(985,261),(981,240),(977,215),(973,190),(971,162)]],
"sideburn_right":[[(1135,120),(1140,139),(1127,163),(1124,188),(1125,220),(1128,250),(1121,276),(1116,264),(1118,239),(1115,215),(1116,188),(1114,171)]],
"braid_left":[[(970,49),(985,45),(1003,64),(1021,82),(1040,99),(1051,114),(1041,135),(1021,137),(1007,123),(993,109),(978,90),(968,69)]],
"braid_right":[[(1130,49),(1141,64),(1134,88),(1122,110),(1102,130),(1083,137),(1066,124),(1065,108),(1085,91),(1105,73),(1118,54)]],
"bun":[[(1017,83),(1041,74),(1070,75),(1091,86),(1110,105),(1115,125),(1103,145),(1082,157),(1050,159),(1025,149),(1009,132),(1007,108)]],
"nape":[[(987,139),(1012,147),(1040,152),(1060,150),(1085,151),(1113,139),(1122,154),(1103,182),(1091,195),(1075,198),(1060,185),(1043,185),(1028,199),(1015,193),(999,181)]],
"ribbon":[[(1033,150),(1052,147),(1071,150),(1087,170),(1095,189),(1081,195),(1070,184),(1075,213),(1074,244),(1078,286),(1066,296),(1058,276),(1049,298),(1040,297),(1045,258),(1041,234),(1041,205),(1038,180),(1027,195),(1012,190),(1020,170)]]}),
"right90":((1229,2,1470,298),[
[(1369,3),(1393,10),(1418,27),(1433,49),(1440,73),(1438,96),(1432,112),(1426,110),(1424,89),(1416,68),(1405,52),(1393,45),(1380,63),(1365,83),(1350,104),(1336,120),(1320,130),(1309,145),(1314,157),(1326,176),(1320,188),(1308,193),(1285,188),(1268,179),(1256,165),(1246,150),(1235,140),(1230,120),(1233,99),(1241,78),(1255,53),(1276,31),(1303,14),(1335,5)],
[(1393,45),(1405,52),(1418,80),(1420,104),(1415,133),(1411,159),(1414,183),(1418,205),(1423,230),(1426,251),(1434,274),(1443,297),(1436,297),(1422,274),(1411,250),(1404,229),(1396,206),(1387,183),(1380,162),(1380,144),(1384,116),(1388,90)]],
{"sideburn_right":[[(1393,45),(1405,52),(1418,80),(1420,104),(1415,133),(1411,159),(1414,183),(1418,205),(1423,230),(1426,251),(1434,274),(1443,297),(1436,297),(1422,274),(1411,250),(1404,229),(1396,206),(1387,183),(1380,162),(1380,144),(1384,116),(1388,90)]],
"ear_cover":[[(1390,49),(1372,75),(1350,104),(1336,120),(1320,130),(1315,141),(1332,132),(1347,133),(1363,140),(1377,131),(1383,108)]],
"braid":[[(1374,10),(1345,16),(1316,29),(1290,49),(1267,74),(1250,96),(1251,115),(1267,132),(1283,132),(1290,120),(1277,103),(1286,86),(1305,65),(1328,43),(1354,24)]],
"bun":[[(1279,78),(1253,81),(1235,100),(1230,120),(1235,140),(1246,150),(1265,160),(1284,151),(1290,132),(1280,113)]],
"nape":[[(1309,145),(1288,144),(1265,160),(1268,179),(1285,188),(1308,193),(1320,188),(1326,176)]],
"ribbon":[[(1265,150),(1251,150),(1239,163),(1235,181),(1241,202),(1242,231),(1251,255),(1256,269),(1262,256),(1260,225),(1268,207),(1270,184),(1265,171)]]})
}

# Refined visible source contours, inspected on the original P401 contact
# sheet. Separate the thin free locks from face and neck. These are
# Lucia-specific prompts, not independent pixel-level ground truth.
TRACE["left45"]=(TRACE["left45"][0],[
[(435,3),(463,4),(489,11),(514,27),(535,51),(548,76),(557,98),(558,123),(549,141),(534,151),(525,147),(521,164),(514,181),(505,192),(493,195),(490,185),(498,169),(507,151),(516,130),(514,116),(506,108),(495,107),(488,113),(485,126),(485,142),(480,151),(475,143),(470,125),(461,105),(450,83),(438,65),(423,50),(410,57),(393,73),(383,93),(377,117),(373,135),(366,148),(359,129),(354,106),(354,85),(362,62),(376,40),(398,20),(419,8)],
[(370,111),(377,111),(378,137),(378,166),(381,195),(385,226),(389,252),(397,277),(397,295),(391,294),(386,276),(380,251),(375,224),(371,195),(368,167),(368,139)],
[(438,66),(449,76),(463,99),(473,123),(481,147),(483,168),(478,188),(469,210),(461,231),(454,253),(450,280),(445,297),(438,297),(444,275),(447,252),(453,230),(461,205),(469,183),(472,165),(467,146),(461,125),(452,107),(445,93)]],TRACE["left45"][2])
TRACE["left45"][2]["sideburn_left"]=[[(370,111),(377,111),(378,137),(378,166),(381,195),(385,226),(389,252),(397,277),(397,295),(391,294),(386,276),(380,251),(375,224),(371,195),(368,167),(368,139)]]
TRACE["left45"][2]["sideburn_right"]=[[(438,66),(449,76),(463,99),(473,123),(481,147),(483,168),(478,188),(469,210),(461,231),(454,253),(450,280),(445,297),(438,297),(444,275),(447,252),(453,230),(461,205),(469,183),(472,165),(467,146),(461,125),(452,107),(445,93)]]
TRACE["left90"]=(TRACE["left90"][0],[
[(731,3),(758,4),(784,10),(810,25),(832,43),(846,65),(858,88),(867,104),(869,120),(863,134),(851,148),(835,157),(827,169),(808,184),(786,190),(776,185),(773,174),(781,161),(787,149),(789,135),(784,126),(772,121),(759,127),(748,139),(741,133),(731,111),(722,90),(710,69),(698,48),(687,49),(680,61),(678,83),(674,100),(668,108),(663,92),(661,73),(666,49),(681,29),(707,13)],
[(697,45),(709,58),(722,79),(735,105),(745,132),(750,157),(744,181),(734,203),(723,222),(712,242),(699,268),(687,294),(681,297),(677,294),(689,269),(700,242),(710,218),(719,193),(726,171),(725,151),(718,128),(710,107),(702,85),(694,65)]],TRACE["left90"][2])
TRACE["left90"][2]["sideburn_left"]=[TRACE["left90"][1][1]]
TRACE["right90"]=(TRACE["right90"][0],[
[(1368,3),(1393,8),(1415,23),(1431,44),(1440,66),(1441,86),(1437,104),(1433,112),(1428,105),(1427,87),(1419,67),(1407,52),(1393,44),(1381,62),(1371,81),(1360,101),(1352,120),(1344,134),(1337,138),(1327,133),(1319,137),(1315,147),(1318,159),(1326,175),(1320,185),(1307,193),(1289,188),(1271,178),(1256,163),(1245,150),(1236,137),(1230,121),(1233,99),(1241,78),(1255,54),(1276,31),(1303,14),(1335,5)],
[(1393,45),(1405,53),(1410,69),(1408,91),(1400,113),(1394,136),(1388,158),(1390,180),(1398,200),(1406,223),(1413,247),(1423,271),(1431,292),(1428,297),(1421,296),(1415,275),(1405,250),(1397,226),(1388,204),(1380,182),(1376,161),(1379,139),(1385,114),(1390,90)],
[(1428,82),(1434,86),(1434,107),(1431,132),(1429,154),(1431,180),(1433,205),(1437,231),(1440,256),(1444,277),(1444,295),(1438,297),(1438,278),(1434,256),(1430,232),(1427,205),(1424,181),(1423,155),(1426,131),(1427,106)]],TRACE["right90"][2])
TRACE["right90"][2]["sideburn_right"]=[TRACE["right90"][1][1],TRACE["right90"][1][2]]
TRACE["right90"][2]["ear_cover"]=[[(1379,59),(1367,83),(1359,101),(1352,120),(1344,134),(1337,138),(1327,133),(1320,136),(1322,123),(1334,112),(1350,91),(1363,71)]]

def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
def poly(polys,box,size):
    w,h=size;x0,y0,x1,y1=box
    p=Image.new("L",(w,h));d=ImageDraw.Draw(p)
    for points in polys:d.polygon([((x-x0)*(w-1)/(x1-x0-1),(y-y0)*(h-1)/(y1-y0-1)) for x,y in points],fill=255)
    return np.asarray(p)>0
def png(mask,path):Image.fromarray(mask.astype(np.uint8)*255).save(path)
def overlay(im,mask,col):
    rgb=np.array(im.convert("RGB"),float);rgb[mask]=rgb[mask]*.60+np.array(col)*.40
    return Image.fromarray(np.uint8(np.clip(rgb,0,255)))
def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
def montage(items,name,cols=5,cell=320):
    im=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(29,29,32));d=ImageDraw.Draw(im)
    for i,(p,label) in enumerate(items):
        p=ImageOps.contain(p.convert("RGB"),(cell-4,cell-4));x=i%cols*cell;y=i//cols*(cell+24)
        im.paste(p,(x+(cell-p.width)//2,y+(cell-p.height)//2));d.text((x+4,y+cell+3),label,fill="white")
    im.save(O/name,quality=95)
def dense_contours(mask,prob,path):
    # 10 samples per extracted marching-squares segment, with
    # fractional-pixel coordinates. This is sampling density, not 10x
    # additional native information or independently measured accuracy.
    from skimage.measure import find_contours
    contours=find_contours(prob.astype(np.float32),.5)
    dense=[];segments=0
    for c in contours:
        if len(c)<4:continue
        segments+=len(c)-1
        t=np.arange((len(c)-1)*10+1)/10.
        dense.append(np.stack([np.interp(t,np.arange(len(c)),c[:,k]) for k in (0,1)],axis=1).astype(np.float32))
    assert dense and segments>0
    np.savez_compressed(path,points=np.concatenate(dense),offsets=np.r_[0,np.cumsum([len(c) for c in dense])],sample_factor=10)
    return {"contour_segments":segments,"dense_points":int(sum(len(c) for c in dense)),"samples_per_segment":10}
def refine(im,trace):
    import cv2
    cv2.setNumThreads(2)
    rgb=np.asarray(im.convert("RGB"));H,W=trace.shape
    # Allow wider local correction on fine tips, retain negative background
    # and skin far from the reviewed contour.
    d=ndi.distance_transform_edt(trace)-ndi.distance_transform_edt(~trace)
    band=max(5,round(min(im.size)*.018))
    # 10 independent configurations at multiple image scales and
    # smoothing strengths. Compute consensus at original working scale.
    trials=[];configs=[]
    for j,(res,blur,bmult) in enumerate(((384,0.,.8),(384,.65,1.2),(512,0.,1.),(512,.55,1.5),(512,1.,.75),(640,0.,1.1),(640,.8,.85),(768,.4,1.3),(768,1.,1.),(896,0.,1.25))):
        w=res;h=round(H*w/W)
        x=cv2.resize(rgb,(w,h),interpolation=cv2.INTER_AREA)
        sd=cv2.resize(d.astype(np.float32),(w,h),interpolation=cv2.INTER_LINEAR)
        inner=sd>band*bmult;outer=sd>-band*bmult
        m=np.full((h,w),cv2.GC_BGD,np.uint8)
        m[outer]=cv2.GC_PR_BGD;m[sd>0]=cv2.GC_PR_FGD;m[inner]=cv2.GC_FGD
        if blur:x=cv2.GaussianBlur(x,(3,3),blur)
        cv2.setRNGSeed(406+j)
        cv2.grabCut(np.ascontiguousarray(x[:,:,::-1]),m,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),3,cv2.GC_INIT_WITH_MASK)
        pm=np.isin(m,[cv2.GC_FGD,cv2.GC_PR_FGD])
        trials.append(cv2.resize(pm.astype(np.float32),(W,H),interpolation=cv2.INTER_LINEAR))
        configs.append({"width":w,"blur":blur,"band_factor":bmult})
    vote=np.mean(trials,axis=0)
    # Independent colour evidence in Lab; softly constrain the uncertain
    # region only. Dark and pale hair are not hard color-gated.
    lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype(np.float32)
    core=d>band;neg=(d<-band)&(d>-4*band)
    def likelihood(roi):
        x=lab[roi];assert len(x)>10
        center=np.median(x,axis=0);scale=np.maximum(np.median(abs(x-center),axis=0)*1.4826,4.)
        return np.sum(((lab-center)/scale)**2,axis=2)
    cost=likelihood(neg)-likelihood(core)
    col=1/(1+np.exp(-np.clip(cost*.15,-20,20)))
    prior=np.clip(.5+d/(2*band),0,1)
    prob=.78*vote+.12*col+.10*prior
    prob[d>band*1.5]=1.;prob[d<-band*1.5]=0.
    # Edge-aware boundary optimization: choose local threshold using
    # measured native-image gradient, not agreement with the 3D model.
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255.
    gy,gx=np.gradient(ndi.gaussian_filter(gray,1.2));grad=np.hypot(gx,gy)
    best=None;history=[]
    for th in (.38,.42,.46,.50,.54,.58,.62):
        m=prob>=th
        edge=m^ndi.binary_erosion(m)
        evidence=float(np.mean(grad[edge])) if edge.any() else 0.
        consistency=float(np.mean(np.where(m,vote,1-vote)[abs(d)<band*1.5]))
        score=evidence*5.+.25*consistency-.10*abs(th-.5)
        history.append({"threshold":th,"edge_strength":evidence,"ensemble_consistency":consistency,"score":score})
        if best is None or score>best[0]:best=(score,th,m)
    th=best[1];final=best[2]
    # Remove only tiny disconnected specks; keep thin valid locks.
    labels,_=ndi.label(final,structure=np.ones((3,3),int));counts=np.bincount(labels.ravel());counts[0]=0
    final=np.isin(labels,np.flatnonzero(counts>=max(12,int(final.sum()*.00004))))
    uncertain=((vote>.15)&(vote<.85))|(abs(prob-th)<.12)
    contour_prob=np.clip(prob-th+.5,0,1)
    contour_prob=np.where(final,np.maximum(contour_prob,.5001),np.minimum(contour_prob,.4999))
    return final,uncertain,{"trace_refined_iou":iou(trace,final),"ensemble_trials":configs,"threshold_trials":history,"chosen_threshold":th,"uncertain_fraction_of_union":float((uncertain&(final|trace)).sum()/max(1,(final|trace).sum()))},contour_prob,vote
def main():
    import time
    started=time.monotonic()
    pre=json.loads((Path("work/p397_input")/"input_audit.json").read_text())
    assert hashlib.sha256(Path(os.environ["FACE_SHEET"]).read_bytes()).hexdigest()==pre["sha256"]
    # This manually inspected trace is specific to the original Lucia
    # sheet. Do not silently reuse as another character's ground truth.
    assert os.environ.get("CHARACTER_ID","lucia")=="lucia"
    A["source_sha256"]=pre["sha256"]
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py")
    precision=runpy.run_path("tools/face-reconstruction/p409_precision.py")
    contact=runpy.run_path("tools/face-reconstruction/p410_contact.py")
    timing={};tick=time.monotonic()
    def mark(n):
        nonlocal tick
        now=time.monotonic();timing[n]=round(now-tick,3);tick=now;A["stage_seconds"]=timing;save()
    face_audit=json.loads((S/"audit.json").read_text());assert face_audit["stages"].get("full_inspection_completed")=="done"
    A["fresh_face_metrics"]={k:face_audit.get(k) for k in ("actual_bald_silhouettes","eye_aperture","mouth_aperture","patch_assy","stage_timing_seconds","checks")}
    A["source_only"]=True;A["old_face_mesh_used"]=False
    helper=runpy.run_path("tools/face-reconstruction/p400_hair_regrow.py")
    reg=json.loads((S/"p397_registration.json").read_text())
    views={};refs={};parts={};source={};ears={};bald={};ribbon={};old_refs={};review=[];part_review=[];confidence_review=[];A["recognition"]={}
    for n,a in src["ANGLES"].items():
        raw=Image.open(N/("hair_"+n+".png")).convert("RGB")
        q=precision["precision_prepare"](src["prepare"],Image.open(N/("bald_"+n+".png")),"bald")
        v={"q":q,"a":a,"h":q["bottom"]-q["top"],"cx":float(np.median(q["center"][145:365]))};views[n]=v
        old=Image.open(S/("p399_clean_"+n+".png")).convert("L");hd=reg[n]
        k=1.24*v["h"]/512;sc=hd["scale"];ox,oy=hd["offset"]
        # Map the exact source pixels through the prior hair-to-bald
        # registration. No previous mask pixels are used in the new trace.
        af=(k/sc,0,(v["cx"]-k*256-ox)/sc,0,k/sc,(q["top"]+v["h"]/2-k*256-oy)/sc)
        old_refs[n]=np.asarray(old.transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
        w,h=raw.size;W=1024;H=round(h*W/w);im=raw.resize((W,H),Image.Resampling.LANCZOS)
        box,polys,regions=TRACE[n];trace=poly(polys,box,(W,H));rib=poly(regions.get("ribbon",[]),box,(W,H))
        trace &= ~rib
        m,uncertain,rec,prob,vote=refine(im,trace);m &= ~rib
        prob=np.where(m,np.maximum(prob,.5001),np.minimum(prob,.4999))
        rec["dense_contours"]=dense_contours(m,prob,O/(n+"_dense_contours.npz"))
        confidence_review.append((overlay(im,uncertain,(240,150,20)),n+" uncertain pixels"))
        partpic=im.copy()
        # Ribbon is isolated, never used as a scalp or hair-positive label.
        png(m,O/(n+"_hair.png"));png(rib,O/(n+"_ribbon.png"));png(uncertain,O/(n+"_uncertainty.png"))
        rs=(af[0]*W/old.width,0,af[2]*W/old.width,0,af[4]*H/old.height,af[5]*H/old.height)
        def registered(mask):
            return np.asarray(Image.fromarray(mask.astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,rs,Image.Resampling.NEAREST))>127
        refs[n]=registered(m);ribbon[n]=registered(rib);parts[n]={}
        for label,p in regions.items():
            if label=="ribbon":continue
            pm=poly(p,box,(W,H))&m
            assert pm.sum()>10,(n,label,"empty recognized part")
            png(pm,O/(n+"_"+label+".png"));parts[n][label]=registered(pm)
            color=(50+((len(parts[n])*67)%200),50+((len(parts[n])*103)%200),50+((len(parts[n])*151)%200))
            partpic=overlay(partpic,pm,color)
            dense_contours(pm,ndi.gaussian_filter(pm.astype(np.float32),.65),O/(n+"_"+label+"_contours.npz"))
        source[n]=im.transform((512,512),Image.Transform.AFFINE,rs,Image.Resampling.BICUBIC,fillcolor=(30,30,30))
        bf=(k,0,v["cx"]-k*256,0,k,q["top"]+v["h"]/2-k*256)
        bald[n]=np.asarray(Image.fromarray(q["mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,bf,Image.Resampling.NEAREST))>127
        if n in ("left90","right90"):
            ears[n]=np.asarray(Image.open(S/("p398_ear_"+n+"_exposed.png")).convert("L").transform((512,512),Image.Transform.AFFINE,bf,Image.Resampling.NEAREST))>0
        assert refs[n].sum()>100,n
        A["recognition"][n]={**rec,"native_size":[w,h],"working_size":[W,H],"old_new_mask_agreement_not_accuracy":iou(refs[n],old_refs[n]),"part_pixels":{x:int(p.sum()) for x,p in parts[n].items()}}
        review.append((overlay(overlay(im,m,(30,210,110)),rib,(100,80,230)),n+" revised hair / ribbon"))
        part_review.append((overlay(partpic,rib,(100,80,230)),n+" distinct hair regions"))
    montage(review,"recognition_review.jpg")
    montage(review,"recognition_dense_review.jpg")
    montage(part_review,"recognition_part_review.jpg")
    montage(confidence_review,"recognition_confidence_review.jpg")
    montage([(overlay(source[n],old_refs[n],(250,90,70)),n+" old mask") for n in views]+[(overlay(overlay(source[n],refs[n],(30,210,110)),ribbon[n],(100,80,230)),n+" revised mask") for n in views],"recognition_before_after.jpg")
    A["recognition_independent_accuracy"]=None;A["target_error_reduction_verified"]=False;A["recognition_note"]="Ten multiscale GrabCut candidates, Lab evidence and boundary edge optimization, 10x contour sampling; no independent pixel truth. Source registration retained, must be checked.";save()
    bpy.ops.wm.open_mainfile(filepath=str((S/"complete_candidate_INCOMPLETE.blend").resolve()))
    scene=bpy.context.scene;cam=scene.camera;skin=bpy.data.objects["Character_skin_continuous"]
    for ob in list(scene.objects):
        if ob.type=="MESH" and ob.name.startswith("Character_hair_"):bpy.data.objects.remove(ob,do_unlink=True)
    for ob in scene.objects:
        if ob.type=="MESH":
            ob.hide_render=False;ob.hide_set(False)
            if ob.animation_data:ob.animation_data.action=None
            if ob.data.shape_keys:
                if ob.data.shape_keys.animation_data:ob.data.shape_keys.animation_data.action=None
                for key in list(ob.data.shape_keys.key_blocks)[1:]:key.value=0.
    scene.frame_set(1);bpy.context.view_layer.update()
    def material(name,rgb):
        m=bpy.data.materials.new(name);m.diffuse_color=(*rgb,1);return m
    def obj(name,color):
        m=bpy.data.meshes.new("P410 empty "+name);ob=bpy.data.objects.new("Character_hair_"+name,m);scene.collection.objects.link(ob);m.materials.append(material(name,color));return ob
    W=[skin.matrix_world@v.co for v in skin.data.vertices]
    tree=BVHTree.FromPolygons(W,[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    boundary=json.loads((S/"p394_scalp_surface.json").read_text())["hairline_z"]
    gen=helper["Regrow"](skin,views,refs,reg,{},boundary,{"neutral":tree},ears)
    gen.parts=parts;meshes=[];records={};params={}
    def add(name,color,builder):
        ob=obj(name,color);pair,rec=builder(ob)
        if pair is None:
            bpy.data.objects.remove(ob,do_unlink=True);raise RuntimeError((name,rec))
        me,t=pair;ob.data=me;meshes.append(ob);records[name]=rec;params[ob]=np.asarray(t)
        return ob
    # Cranial meridians are fitted to the head by ray casting, not a
    # rectangular visual hull. The old measured hairline is a seed only.
    records["shell_fit"]=gen.build_shell(1.0)
    add("growth_surface",(.40,.29,.24),lambda ob:(gen.shell_mesh(ob,"P410"),{"from":"actual scalp rays"}))
    for name in ("crown_left","crown_right","rear_base"):
        add(name,(.48,.35,.29),lambda ob,n=name:(gen.ribbons(ob,n,"P410"),{"from":"scalp meridian guides"}))
    for name,count,col in (("fringe_left",16,(.62,.45,.34)),("fringe_right",16,(.62,.45,.34)),("sideburn_left",10,(.55,.40,.30)),("sideburn_right",10,(.55,.40,.30)),("ear_cover_left",10,(.48,.35,.30)),("ear_cover_right",10,(.48,.35,.30)),("ear_back_left",8,(.42,.32,.26)),("ear_back_right",8,(.42,.32,.26)),("nape",12,(.42,.32,.26))):
        add(name,col,lambda ob,n=name,c=count:gen.lock(ob,n,c,1.0,"P410"))
    # Back and side projections jointly locate the bun. Back controls
    # lateral/vertical position; side controls front-back extent.
    def bounds(m):
        y,x=np.where(m);assert len(x)>20
        return (x.min(),y.min(),x.max(),y.max())
    def u(x):return (x-256)*1.24/512
    def z(y):return .5-(y-256)*1.24/512
    b=bounds(parts["back"]["bun"]);l=bounds(parts["left90"]["bun"]);r=bounds(parts["right90"]["bun"])
    yc1=u((l[0]+l[2])/2);yc2=-u((r[0]+r[2])/2)
    center=np.array([-u((b[0]+b[2])/2),(yc1+yc2)/2,z((b[1]+b[3])/2)])
    rad=np.array([abs(u(b[2])-u(b[0]))/2, max(.015,(abs(u(l[2])-u(l[0]))+abs(u(r[2])-u(r[0])))/4),abs(z(b[3])-z(b[1]))/2])
    # Keep rear bun behind the cranial skin; estimated thickness is not measured.
    center[1]=max(center[1],gen.center[1]+.035)
    def unit(p):return p/max(1e-9,np.linalg.norm(p))
    def sweep(ob,P,R,ratio=.62):
        V=[];F=[];uv=[];t=[];K=16;prev=None
        for i,(p,r) in enumerate(zip(P,R)):
            tangent=unit(P[min(i+1,len(P)-1)]-P[max(0,i-1)])
            seed=np.array([0.,0.,1.]) if abs(tangent[2])<.85 else np.array([1.,0.,0.])
            q=unit((seed if prev is None else prev)-tangent*np.dot(seed if prev is None else prev,tangent));prev=q
            s=np.cross(tangent,q)
            for j in range(K):
                a=j*2*np.pi/K;V.append(p+r*(q*np.cos(a)+ratio*s*np.sin(a)));uv.append((j/K,i/(len(P)-1)));t.append(i/(len(P)-1))
                if i:
                    x=(i-1)*K+j;y=(i-1)*K+(j+1)%K;F.append((x,y,y+K,x+K))
        F.extend([tuple(range(K-1,-1,-1)),tuple((len(P)-1)*K+j for j in range(K))])
        return helper["mesh_data"](ob,V,F,uv,t,"P410")
    def bun(ob):
        # Spiral centerline, with tapering elliptical sections, not a block.
        t=np.linspace(0,1,170);a=t*2*np.pi*2.2
        rr=.15+.78*t
        P=center+np.stack((rad[0]*rr*np.cos(a),rad[1]*(.65+.25*np.cos(a*1.4)),rad[2]*rr*np.sin(a)),axis=1)
        R=np.full(len(t),max(.009,min(rad[0],rad[2])*.25));R*=.65+.35*np.sin(np.pi*t)
        return sweep(ob,P,R,.85),{"center":center.tolist(),"radii_inferred":rad.tolist(),"method":"back/side triangulated spiral sweep"}
    add("rear_hair_bun",(.47,.33,.27),bun)
    shell=gen.shell.reshape(-1,3)
    def braid(ob,label):
        m=parts["back"][label];ys=np.flatnonzero(m.any(axis=1));sample=np.linspace(ys[0],ys[-1],70)
        P=[];R=[]
        for y in sample:
            x=np.flatnonzero(m[int(round(y))]);x0=float(np.median(x))
            p0=np.array([-u(x0),0,z(y)])
            dist=((shell[:,0]-p0[0])/.05)**2+((shell[:,2]-p0[2])/.05)**2+np.where(shell[:,1]>gen.center[1],0,100.)
            p=shell[int(dist.argmin())].copy();p[1]+=.009
            P.append(p);R.append(np.clip(len(x)*1.24/512*.25,.006,.023))
        P=ndi.gaussian_filter1d(P,2,axis=0);R=ndi.gaussian_filter1d(R,2)
        # Interlaced three distinct swept locks with smooth alternating depth.
        V=[];F=[];uv=[];tt=[]
        for j in range(3):
            t=np.linspace(0,1,len(P));a=2*np.pi*(t*5+j/3)
            Q=P+np.stack((.009*np.sin(a),.009*np.cos(a),np.zeros(len(t))),axis=1)
            me,ts=sweep(ob,Q,np.maximum(.005,R*.58),.8)
            off=len(V);V.extend([tuple(v.co) for v in me.vertices]);F.extend([tuple(off+k for k in f.vertices) for f in me.polygons]);uv.extend([(0,float(x)) for x in ts]);tt.extend(ts.tolist())
            bpy.data.meshes.remove(me)
        return helper["mesh_data"](ob,V,F,uv,tt,"P410_braid"),{"method":"three interlaced scalp-guided sweeps","source":label}
    for label in ("braid_left","braid_right"):
        add(label,(.58,.42,.31),lambda ob,n=label:braid(ob,n))
    def ribbon_mesh(ob,side):
        m=ribbon["back"];ys=np.flatnonzero(m.any(axis=1));ys=ys[ys>=ys[0]+int(len(ys)*.12)]
        P=[];R=[]
        for y in np.linspace(ys[0],ys[-1],90):
            xs=np.flatnonzero(m[int(round(y))]);xs=xs[xs<256] if side==1 else xs[xs>=256]
            if len(xs)==0:continue
            P.append([-u(float(np.median(xs))),center[1]+rad[1]*.8+.015*np.sin(y/18),z(y)])
            R.append(max(.002,len(xs)*1.24/512*.46))
        return sweep(ob,np.array(P),np.array(R),.12),{"method":"separate back-view ribbon strip; depth inferred"}
    add("ribbon_left",(.12,.15,.29),lambda ob:ribbon_mesh(ob,1))
    add("ribbon_right",(.12,.15,.29),lambda ob:ribbon_mesh(ob,-1))
    A["geometry_parts"]=records;A["dense_sampling_scope"]="2D source contours only; Blender projection remains 512px";A["registration_reused_as_seed"]=True;A["unobserved_vertical_views"]="inferred only";save()
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard";scene.display.shading.background_type="WORLD";scene.world.color=(.12,.12,.12)
    scene.display.shading.color_type="MATERIAL";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False
    bpy.context.preferences.filepaths.save_version=0
    white=material("P410 mask white",(1,1,1));black=material("P410 mask black",(0,0,0))
    def render(path,a,e=0,mask=False):
        c=Vector((0,0,.5));aa,ee=math.radians(a),math.radians(e)
        cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=1.24
        out=Path(path).resolve();scene.render.image_settings.file_format="PNG" if mask else "JPEG";scene.render.image_settings.quality=95
        mats=[];hidden=[];wc=tuple(scene.world.color);old_color=scene.display.shading.color_type
        try:
            scene.display.shading.light="FLAT" if mask else "STUDIO"
            if mask:
                scene.display.shading.color_type="MATERIAL"
                scene.world.color=(0,0,0)
                if mask=="skin":
                    for ob in meshes:hidden.append((ob,ob.hide_render));ob.hide_render=True
                for ob in scene.objects:
                    if ob.type!="MESH" or ob.hide_render:continue
                    old=list(ob.data.materials);mats.append((ob,old));ob.data.materials.clear();ob.data.materials.append(white if (ob==skin if mask=="skin" else ob in meshes and "ribbon" not in ob.name) else black)
            with tempfile.TemporaryDirectory() as td:
                cp=Path(td)/"view.blend";bpy.ops.wm.save_as_mainfile(filepath=str(cp),copy=True,compress=False)
                env=os.environ.copy();env.update(LIBGL_ALWAYS_SOFTWARE="1",LP_NUM_THREADS="2",OMP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true")
                expr="import bpy;bpy.context.scene.render.filepath="+repr(str(out))+";bpy.ops.render.render(write_still=True)"
                for _ in range(2):
                    if out.exists():out.unlink()
                    rr=subprocess.run([bpy.app.binary_path,"-b",str(cp),"-t","2","--python-exit-code","1","--python-expr",expr],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=75)
                    if rr.returncode==0 and out.is_file():return Image.open(out).copy()
                raise RuntimeError("render failed "+str(out))
        finally:
            scene.world.color=wc;scene.display.shading.light="STUDIO";scene.display.shading.color_type=old_color
            for ob,was in hidden:ob.hide_render=was
            for ob,old in mats:
                ob.data.materials.clear()
                for m in old:ob.data.materials.append(m)

    extra=runpy.run_path("tools/face-reconstruction/p407_full_review_helpers.py")
    # Freeze calibration based on independent bald silhouette before hair
    # scoring. Initial geometry is re-fitted against this fixed reference.
    A["stages"]={"recognition":"done","initial_geometry":"done"};mark("recognition_and_initial_geometry")
    calibration,cpics=extra["calibrate"](bald,refs,parts,ribbon,source,ears,views,render,O)
    A["calibration"]=calibration;A["stages"]["bald_registration"]="done";montage(cpics,"registration_review.jpg");save()
    A["assembly_before_fit"]=precision["repair_assy"](meshes,skin,params,"before_regression");mark("initial_root_clearance")
    A["pre_uv_contact"]=contact["prepare"](meshes,skin,params,"before_regression");mark("pre_uv_contact")
    first,base_masks,last,retained=extra["optimize"](meshes,skin,views,refs,ears,render,O,save,A,params,seconds=180)
    A["assembly_after_fit"]=precision["repair_assy"](meshes,skin,params,"after_regression");mark("source_fit_and_static_repair")
    A["final_pre_uv_contact"]=contact["prepare"](meshes,skin,params,"after_regression");mark("final_pre_uv_contact")
    A["stages"]["mesh_regression"]="done";save()
    def compare_masks(g,n):
        ref=refs[n];im=source[n]
        for m,col in ((g&ref,(35,220,100)),(ref&~g,(240,60,55)),(g&~ref,(55,130,245))):im=overlay(im,m,col)
        return im
    montage([(compare_masks(first[n],n),n+" before %.2f%%"%(100*base_masks[n])) for n in views]+[(compare_masks(last[n],n),n+" after %.2f%%"%(100*retained[n])) for n in views],"fit_before_after.jpg")
    # Part-level assembly inspection: report loose components and scalp
    # penetration; keep connected intentional individual strands separate.
    import bmesh
    assy={}
    for ob in meshes:
        bm=bmesh.new();bm.from_mesh(ob.data)
        seen=set();sizes=[]
        for vertex in bm.verts:
            if vertex in seen:continue
            seen.add(vertex);stack=[vertex];count=0
            while stack:
                v=stack.pop();count+=1
                for e in v.link_edges:
                    u=e.other_vert(v)
                    if u not in seen:seen.add(u);stack.append(u)
            sizes.append(count)
        # Tiny isolated mesh fragments are not intentional full strands.
        bad=[v for v in bm.verts if not v.link_faces]
        if bad:bmesh.ops.delete(bm,geom=bad,context="VERTS")
        # Topology changes would invalidate the guide parameter weights;
        # P406 sweep parts normally have no isolated vertices. Fail rather
        # than silently use wrong weights if the guard finds any.
        assert not bad,(ob.name,"isolated vertices need topology-safe correction")
        assy[ob.name]={"connected_components":len(sizes),"smallest_component":min(sizes),"nonmanifold_edges":sum(not e.is_manifold for e in bm.edges)}
        bm.free()
    A["assembly_review"]=assy;A["stages"]["assembly_inspection"]="done";save()
    A["texture_uv"]=extra["texture"](meshes,views,refs,ribbon,source,O)
    # Confirm the retained face actually has image texture nodes. Pack
    # all original images for a portable .blend and GLB.
    face_images=[]
    for mat in skin.data.materials:
        if mat and mat.use_nodes:
            for node in mat.node_tree.nodes:
                if node.type=="TEX_IMAGE" and node.image:
                    face_images.append(node.image.name);mat.node_tree.nodes.active=node
    assert face_images,"retained face has no actual image texture"
    bpy.ops.file.pack_all()
    A["face_texture_images"]=face_images;A["stages"]["original_uv_textures"]="done";mark("uv_texture")
    scene.display.shading.color_type="TEXTURE"
    A["pose_review"]=extra["rig_and_pose"](meshes,skin,params,helper,scene,render,O,montage)
    A["dynamic_contact"]=contact["dynamic_check"](meshes,skin,params);mark("rig_and_combined_pose_contact")
    A["stages"]["morph_sway_checks"]="done";save()

    pics=[];scores={};old_scores={}
    for n,v in views.items():
        got=np.asarray(render(O/(n+"_render_mask.png"),v["a"],mask=True).convert("RGB")).max(axis=2)>127
        ref=refs[n];scores[n]=iou(got,ref);old_scores[n]=iou(got,old_refs[n])
        im=source[n]
        for m,col in ((got&ref,(35,220,100)),(ref&~got,(240,60,55)),(got&~ref,(55,130,245))):im=overlay(im,m,col)
        pics.append((im,n+" revised IoU %.2f%%"%(100*scores[n])))
    montage(pics,"overlay_review.jpg");A["final_iou"]=scores;A["old_mask_iou_comparison"]=old_scores;A["target_met_observed"]=all(x>=.95 for x in scores.values());save()
    for plane in ("horizontal","vertical"):
        pics=[]
        for a in range(0,360,30):
            p=O/(plane+"_%03d.jpg"%a);im=render(p,a if plane=="horizontal" else 0,0 if plane=="horizontal" else a)
            pics.append((im,plane+" %d deg"%a+(" inferred" if plane=="vertical" else "")))
        montage(pics,plane+"_360_review.jpg",cols=4)
    # Independent mesh inspection and output; no approval on silhouette
    # agreement alone. Part rig/sway, final textures and collision still gates.
    A["mesh_counts"]={ob.name:len(ob.data.vertices) for ob in meshes}
    A["not_validated"]=["independent mask accuracy","internal hair depth","continuous collision","final texture artistic approval","unobserved views","actual audio sync"];A["stages"]["rotation_review"]="done";A["hair_95_is_advisory"]=True;A["hair_geometry_gate"]=bool(A["assembly_after_fit"]["free_vertex_penetration_count"]==0 and A["pose_review"]["sampled_collision_free"] and all(v["attachment"] is None or v["attachment"]["after_root_gap"]<=.012 for v in A["assembly_after_fit"]["parts"].values()));A["hair_geometry_gate"]=bool(A["final_pre_uv_contact"]["triangle_pairs_after"]==0 and A["final_pre_uv_contact"]["anchor_failures"]==0 and A["dynamic_contact"]["sampled_triangle_clear"] and A["pose_review"]["sampled_collision_free"]);A["quality_pass"]=False;A["releaseApproved"]=False;A["hair_visual_approval_required"]=True
    bpy.ops.object.select_all(action="DESELECT")
    for ob in scene.objects:
        if (ob.type=="MESH" and ob.name.startswith("Character_")) or (ob.type=="ARMATURE" and "hair_root" in ob.data.bones):ob.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str((O/"P410_full_head_REVIEW.blend").resolve()),copy=True,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/"P410_full_head_REVIEW.glb").resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=True)
    A["stages"]["export"]="done";A["status"]="diagnostic_complete";A["elapsed_seconds"]=time.monotonic()-started;mark("rotation_render_and_export")
try:main()
except Exception as e:
    A["status"]="failure";A["error"]=str(e);save();traceback.print_exc();raise
