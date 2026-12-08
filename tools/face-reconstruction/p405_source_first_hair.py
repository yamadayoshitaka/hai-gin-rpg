"""P405: source-first boundary review and independent scalp/guide reconstruction.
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
O=Path("work/p405");O.mkdir(parents=True,exist_ok=True)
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
def refine(im,trace):
    # GrabCut only in the uncertain border. Protect reviewed hair core
    # and explicitly negative background/face/ear/neck outside the band.
    # Compare two independent scales, keep narrow disagreement as uncertain.
    import cv2
    rgb=np.asarray(im.convert("RGB"));band=max(2,round(min(im.size)*.009))
    inner=ndi.binary_erosion(trace,iterations=band);outer=ndi.binary_dilation(trace,iterations=band)
    prior=np.full(trace.shape,cv2.GC_BGD,np.uint8)
    prior[outer]=cv2.GC_PR_BGD;prior[trace]=cv2.GC_PR_FGD;prior[inner]=cv2.GC_FGD
    trials=[]
    for blur in (0.,.8):
        m=prior.copy();x=rgb if not blur else cv2.GaussianBlur(rgb,(3,3),blur)
        cv2.setRNGSeed(405)
        cv2.grabCut(np.ascontiguousarray(x[:,:,::-1]),m,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),4,cv2.GC_INIT_WITH_MASK)
        trials.append(np.isin(m,[cv2.GC_FGD,cv2.GC_PR_FGD])&outer|inner)
    uncertain=(trials[0]^trials[1])|(outer&~inner)
    final=inner|((trials[0]&trials[1])|(trace&(trials[0]|trials[1])))
    return final,uncertain,{"trace_refined_iou":iou(trace,final),"two_scale_agreement":iou(*trials),"uncertain_fraction_of_union":float((uncertain&(final|trace)).sum()/max(1,(final|trace).sum()))}
def main():
    pre=json.loads((Path("work/p397_input")/"input_audit.json").read_text())
    assert hashlib.sha256(Path(os.environ["FACE_SHEET"]).read_bytes()).hexdigest()==pre["sha256"]
    # This manually inspected trace is specific to the original Lucia
    # sheet. Do not silently reuse as another character's ground truth.
    assert os.environ.get("CHARACTER_ID","lucia")=="lucia"
    A["source_sha256"]=pre["sha256"]
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py")
    helper=runpy.run_path("tools/face-reconstruction/p400_hair_regrow.py")
    reg=json.loads((S/"p397_registration.json").read_text())
    views={};refs={};parts={};source={};ears={};bald={};ribbon={};old_refs={};review=[];A["recognition"]={}
    for n,a in src["ANGLES"].items():
        raw=Image.open(N/("hair_"+n+".png")).convert("RGB")
        q=src["prepare"](Image.open(N/("bald_"+n+".png")),"bald")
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
        m,uncertain,rec=refine(im,trace);m &= ~rib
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
        source[n]=im.transform((512,512),Image.Transform.AFFINE,rs,Image.Resampling.BICUBIC,fillcolor=(30,30,30))
        bf=(k,0,v["cx"]-k*256,0,k,q["top"]+v["h"]/2-k*256)
        bald[n]=np.asarray(Image.fromarray(q["mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,bf,Image.Resampling.NEAREST))>127
        if n in ("left90","right90"):
            ears[n]=np.asarray(Image.open(S/("p398_ear_"+n+"_exposed.png")).convert("L").transform((512,512),Image.Transform.AFFINE,bf,Image.Resampling.NEAREST))>0
        assert refs[n].sum()>100,n
        A["recognition"][n]={**rec,"native_size":[w,h],"working_size":[W,H],"old_new_mask_agreement_not_accuracy":iou(refs[n],old_refs[n]),"part_pixels":{x:int(p.sum()) for x,p in parts[n].items()}}
        review.append((overlay(overlay(im,m,(30,210,110)),rib,(100,80,230)),n+" revised hair / ribbon"))
    montage(review,"recognition_review.jpg")
    montage([(overlay(source[n],old_refs[n],(250,90,70)),n+" old mask") for n in views]+[(overlay(overlay(source[n],refs[n],(30,210,110)),ribbon[n],(100,80,230)),n+" revised mask") for n in views],"recognition_before_after.jpg")
    A["recognition_independent_accuracy"]=None;A["recognition_note"]="Reviewed contour plus two-scale constrained GrabCut; no independent pixel truth. Source registration retained, must be checked.";save()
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
        m=bpy.data.meshes.new("P405 empty "+name);ob=bpy.data.objects.new("Character_hair_"+name,m);scene.collection.objects.link(ob);m.materials.append(material(name,color));return ob
    W=[skin.matrix_world@v.co for v in skin.data.vertices]
    tree=BVHTree.FromPolygons(W,[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    boundary=json.loads((S/"p394_scalp_surface.json").read_text())["hairline_z"]
    gen=helper["Regrow"](skin,views,refs,reg,{},boundary,{"neutral":tree},ears)
    gen.parts=parts;meshes=[];records={}
    def add(name,color,builder):
        ob=obj(name,color);pair,rec=builder(ob)
        if pair is None:
            bpy.data.objects.remove(ob,do_unlink=True);raise RuntimeError((name,rec))
        me,t=pair;ob.data=me;meshes.append(ob);records[name]=rec
        return ob
    # Cranial meridians are fitted to the head by ray casting, not a
    # rectangular visual hull. The old measured hairline is a seed only.
    records["shell_fit"]=gen.build_shell(1.0)
    add("growth_surface",(.40,.29,.24),lambda ob:(gen.shell_mesh(ob,"P405"),{"from":"actual scalp rays"}))
    for name in ("crown_left","crown_right","rear_base"):
        add(name,(.48,.35,.29),lambda ob,n=name:(gen.ribbons(ob,n,"P405"),{"from":"scalp meridian guides"}))
    for name,count,col in (("fringe_left",16,(.62,.45,.34)),("fringe_right",16,(.62,.45,.34)),("sideburn_left",10,(.55,.40,.30)),("sideburn_right",10,(.55,.40,.30)),("ear_cover_left",10,(.48,.35,.30)),("ear_cover_right",10,(.48,.35,.30)),("ear_back_left",8,(.42,.32,.26)),("ear_back_right",8,(.42,.32,.26)),("nape",12,(.42,.32,.26))):
        add(name,col,lambda ob,n=name,c=count:gen.lock(ob,n,c,1.0,"P405"))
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
        return helper["mesh_data"](ob,V,F,uv,t,"P405")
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
        return helper["mesh_data"](ob,V,F,uv,tt,"P405_braid"),{"method":"three interlaced scalp-guided sweeps","source":label}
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
    A["geometry_parts"]=records;A["registration_reused_as_seed"]=True;A["unobserved_vertical_views"]="inferred only";save()
    scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.view_settings.view_transform="Standard";scene.display.shading.background_type="WORLD";scene.world.color=(.12,.12,.12)
    scene.display.shading.color_type="MATERIAL";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False
    bpy.context.preferences.filepaths.save_version=0
    white=material("P405 mask white",(1,1,1));black=material("P405 mask black",(0,0,0))
    def render(path,a,e=0,mask=False):
        c=Vector((0,0,.5));aa,ee=math.radians(a),math.radians(e)
        cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=1.24
        out=Path(path).resolve();scene.render.image_settings.file_format="PNG" if mask else "JPEG";scene.render.image_settings.quality=95
        mats=[];wc=tuple(scene.world.color)
        try:
            scene.display.shading.light="FLAT" if mask else "STUDIO"
            if mask:
                scene.world.color=(0,0,0)
                for ob in scene.objects:
                    if ob.type!="MESH" or ob.hide_render:continue
                    old=list(ob.data.materials);mats.append((ob,old));ob.data.materials.clear();ob.data.materials.append(white if ob in meshes and "ribbon" not in ob.name else black)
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
            scene.world.color=wc;scene.display.shading.light="STUDIO"
            for ob,old in mats:
                ob.data.materials.clear()
                for m in old:ob.data.materials.append(m)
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
    A["not_validated"]=["independent mask accuracy","registration residual","dynamic sway","full collision","final texture","unobserved views"]
    bpy.ops.object.select_all(action="DESELECT")
    for ob in scene.objects:
        if ob.type=="MESH" and ob.name.startswith("Character_"):ob.select_set(True)
    bpy.ops.wm.save_as_mainfile(filepath=str((O/"P405_hair_parts_REVIEW.blend").resolve()),copy=True,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/"P405_hair_parts_REVIEW.glb").resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=False)
    A["status"]="diagnostic_complete";save()
try:main()
except Exception as e:
    A["status"]="failure";A["error"]=str(e);save();traceback.print_exc();raise
