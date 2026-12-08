"""P417 native groom silhouette trial in Blender. No old character hair geometry.
Four horizontal observations are registered; top/underside retained separately.
Review-only until measured render, component, and collision gates pass."""
import bpy,bmesh,math,json,hashlib,os,runpy,traceback
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from PIL import Image,ImageDraw,ImageOps
from mathutils import Vector
from mathutils.bvhtree import BVHTree
O=Path("work/p417");O.mkdir(parents=True,exist_ok=True)
N=Path("work/p412/native")
F=Path("work/p386")
A={"revision":"P422","status":"failure","releaseApproved":False,"quality_pass":False,"target_iou":.95,"stages":{},"parts":{}}
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2,allow_nan=False))
def stage(n): A["stages"][n]="done";save()
def montage(items,name,cols=4,cell=320):
    if not items:return
    out=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(35,35,39));d=ImageDraw.Draw(out)
    for i,(im,n) in enumerate(items):
        im=ImageOps.contain(im.convert("RGB"),(cell-4,cell-4));x=i%cols*cell;y=i//cols*(cell+24);out.paste(im,(x+(cell-im.width)//2,y));d.text((x+5,y+cell+3),n,fill="white")
    out.save(O/name,quality=94)
def load(n):return np.asarray(Image.open(N/(n+".png")).convert("RGB"),np.uint8)
def mask(im):
    b=np.r_[im[:,0:3].reshape(-1,3),im[:,-3:].reshape(-1,3)]
    bg=np.median(b,axis=0);delta=np.linalg.norm(im.astype(float)-bg,axis=2)
    m=ndi.binary_closing(delta>15,iterations=1)
    lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0
    m=np.isin(lab,np.flatnonzero(cnt>=max(9,round(m.size*.0003))))
    assert .03<m.mean()<.88,"invalid isolated groom foreground"
    return m
# Source-specific reviewed native contours, NOT a generic reusable trace.
# SHA is checked before using the coordinates.
P421_TRACE={"front":[[129,10],[146,11],[166,17],[182,28],[195,43],[209,53],[216,69],[216,84],[226,101],[225,121],[223,137],[216,151],[213,171],[205,192],[197,216],[192,234],[195,247],[189,245],[185,237],[185,224],[191,199],[196,180],[197,165],[190,152],[181,132],[174,112],[165,94],[153,77],[143,69],[129,69],[119,71],[110,83],[101,99],[91,118],[82,136],[74,153],[68,167],[68,185],[75,210],[79,224],[77,240],[69,249],[72,238],[73,225],[65,205],[58,189],[51,168],[47,153],[40,144],[36,129],[35,113],[40,94],[44,82],[44,67],[50,56],[59,47],[70,31],[88,19],[109,13]],"left90":[[25,96],[28,77],[39,61],[52,51],[69,39],[87,24],[110,15],[134,12],[157,15],[179,25],[199,42],[213,61],[222,85],[232,95],[237,112],[235,125],[240,135],[244,151],[240,165],[229,178],[231,201],[237,219],[240,232],[229,229],[218,241],[208,247],[204,230],[205,210],[206,193],[191,201],[174,197],[158,188],[147,171],[138,151],[122,150],[111,145],[99,142],[108,159],[110,179],[103,199],[93,219],[88,235],[89,250],[83,242],[80,229],[83,215],[89,196],[88,178],[80,159],[66,138],[57,116],[52,94],[47,79],[42,83],[39,98],[40,122],[44,143],[39,152],[31,135],[27,118]],"right90":[[218,59],[226,72],[229,90],[228,109],[224,131],[216,146],[210,153],[214,137],[218,116],[217,96],[211,80],[207,89],[201,108],[192,130],[177,148],[170,166],[169,184],[165,204],[169,222],[172,239],[168,248],[163,234],[159,222],[153,204],[149,182],[149,161],[156,142],[141,150],[124,149],[111,146],[104,169],[91,185],[76,197],[59,200],[52,191],[49,210],[48,225],[42,244],[36,229],[21,244],[18,229],[20,215],[27,198],[30,183],[19,178],[13,163],[11,149],[15,135],[12,120],[16,104],[27,87],[34,67],[47,48],[64,32],[85,20],[109,12],[132,12],[154,19],[176,29],[193,41],[207,48]],"back":[[120,11],[142,14],[160,20],[181,35],[195,52],[204,70],[207,87],[212,103],[216,123],[214,145],[210,158],[205,172],[197,187],[194,206],[186,223],[184,239],[180,232],[183,213],[188,196],[188,183],[173,184],[170,202],[159,200],[171,238],[157,257],[139,226],[123,204],[107,226],[93,258],[79,241],[91,210],[95,201],[78,204],[75,183],[61,181],[59,198],[64,220],[69,237],[65,239],[57,223],[49,205],[44,185],[38,173],[32,153],[29,136],[31,116],[34,96],[42,79],[47,59],[63,37],[83,23],[102,15]],"top":[[120,12],[145,16],[163,22],[182,38],[198,57],[209,81],[214,102],[220,125],[219,148],[214,166],[206,182],[204,199],[198,211],[188,226],[171,233],[155,230],[142,221],[130,212],[119,208],[108,215],[95,225],[81,232],[65,230],[53,224],[45,212],[45,196],[39,183],[33,165],[30,146],[30,123],[34,103],[42,82],[50,61],[64,43],[82,27],[100,17]],"underside":[[112,14],[128,17],[141,12],[159,17],[178,28],[196,48],[210,71],[220,95],[225,119],[224,142],[218,162],[208,181],[198,195],[196,210],[192,219],[190,239],[185,255],[178,239],[177,222],[163,227],[145,232],[126,230],[108,229],[91,224],[76,215],[75,237],[70,257],[64,242],[61,224],[58,209],[48,196],[38,179],[31,161],[27,140],[25,120],[31,97],[41,73],[56,52],[71,34],[91,21]]}
def reviewed_groom_mask(im,n):
    import cv2
    from PIL import ImageDraw
    p=Image.new("L",(im.shape[1],im.shape[0]))
    ImageDraw.Draw(p).polygon([tuple(v) for v in P421_TRACE[n]],fill=255)
    m=np.asarray(p)>0
    inner=ndi.binary_erosion(m,iterations=3);outer=ndi.binary_dilation(m,iterations=4)
    g=np.full(m.shape,cv2.GC_BGD,np.uint8);g[outer]=cv2.GC_PR_BGD;g[m]=cv2.GC_PR_FGD;g[inner]=cv2.GC_FGD
    cv2.grabCut(im.copy(),g,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),3,cv2.GC_INIT_WITH_MASK)
    f=(g==cv2.GC_FGD)|(g==cv2.GC_PR_FGD)
    assert .15<float(f.mean())<.65
    if n=="front":
        assert not f[130,126] and not f[200,126],"front face aperture is not empty"
    A.setdefault("reviewed_native_groom",{})[n]={"pixels":int(f.sum()),"fraction":float(f.mean()),"source_specific":True,"boundary_method":"reviewed contour and bounded GrabCut","not_ground_truth":True}
    return f
def blue(im):
    r,g,b=np.moveaxis(im.astype(float),2,0)
    return (b>r*1.07)&(b>g*1.07)&(b>35)&(r<135)
def tree_for(obs,evaluated=False):
    vv=[];ff=[];dg=bpy.context.evaluated_depsgraph_get()
    for ob in obs:
        eo=ob.evaluated_get(dg) if evaluated else ob;me=eo.to_mesh() if evaluated else eo.data;off=len(vv)
        vv.extend(eo.matrix_world@v.co for v in me.vertices);ff.extend(tuple(off+i for i in p.vertices) for p in me.polygons)
        if evaluated:eo.to_mesh_clear()
    return BVHTree.FromPolygons(vv,ff,all_triangles=False)
def signed(tree,p):
    hit,n,_,dist=tree.find_nearest(Vector(p))
    if hit is None:return 1.
    return float((Vector(p)-hit).dot(n))
def main():
    base=json.loads((F/"audit.json").read_text());source=json.loads(Path("work/p412/audit.json").read_text())
    assert base["revision"]=="P415" and base["stages"]["face_stage_review_complete"]=="done" and base["patch_assy"]["passed"]
    assert base["p415_source_contract"]["source_sha256"]==source["source_sha256"]==hashlib.sha256(Path(os.environ["FACE_SHEET"]).read_bytes()).hexdigest()
    dims=json.loads((F/"source_dimensions.json").read_text())
    lms=json.loads((F/"action_source_landmarks.json").read_text())
    bpy.ops.wm.open_mainfile(filepath=str((F/"complete_candidate_INCOMPLETE.blend").resolve()))
    scene=bpy.context.scene;scene.frame_set(1)
    skin=bpy.data.objects["Character_skin_continuous"];assert skin and skin.data.shape_keys
    # Preserve face animation and existing topology. New hair only.
    assert not any(o.name.startswith("Character_hair_") for o in scene.objects)
    neutral=tree_for([skin]);head=np.array([tuple(skin.matrix_world@v.co) for v in skin.data.vertices])
    A["input"]={"sha256":source["source_sha256"],"base_face_stage":"P416","old_hair_used":False}
    src=runpy.run_path("tools/face-reconstruction/p372_common_input.py",run_name="p417_source")
    VIEWS={"front":("front",0),"left90":("left_facing",90),"back":("back",180),"right90":("right_facing",270)}
    views={};pics=[];polar={}
    A["source_roles"]={"groom":"independent geometry and UV evidence","bald":"head fitting coordinate basis","hair_head":"attachment and visible coverage evidence","detail_ribbon":"ornament reference pending separate fit"}
    for n,(label,angle) in VIEWS.items():
        bald=load("bald_"+label);attached=load("hair_head_"+label);groom=load("groom_"+label)
        gm=reviewed_groom_mask(groom,n);q=src["prepare"](Image.fromarray(bald),"bald");h=float(q["bottom"]-q["top"]);cx=float(np.median(q["center"][145:365]));top=float(q["top"])
        # Use the same neutral face coordinates as P414/P416. Match stable
        # projected facial landmarks between hair-on and bald portraits.
        key="hair_"+n;bk="bald_"+n
        if n!="back" and lms.get(key,{}).get("detected") and lms.get(bk,{}).get("detected"):
            aa=np.array(lms[key]["points"]);bb=np.array(lms[bk]["points"])
            ids=[1,4,6,19,33,133,152,168,263,362,291,61] if n=="front" else [1,4,6,19,152,168]
            x=aa[ids,:2];y=bb[ids,:2];xm=x.mean(0);ym=y.mean(0)
            scale=float(np.clip(np.sum((x-xm)*(y-ym))/max(1e-7,np.sum((x-xm)**2)),.65,1.45))
            shift=ym-scale*xm;err=float(np.median(np.linalg.norm(x*scale+shift-y,axis=1)))
        else:
            scale=bald.shape[0]/attached.shape[0];shift=np.array([(bald.shape[1]-attached.shape[1]*scale)/2,0.]);err=None
        # Register isolated hair with its attached portrait. Search bounded
        # isotropic scale and translation using the matching native hair color
        # and gradient pattern on mask interior (not surrounding skin).
        import cv2
        gray=cv2.cvtColor(groom,cv2.COLOR_RGB2GRAY).astype(np.float32)
        target=cv2.cvtColor(attached,cv2.COLOR_RGB2GRAY).astype(np.float32)
        gy,gx=np.where(gm);box=(int(gx.min()),int(gy.min()),int(gx.max()+1),int(gy.max()+1))
        x0,y0,x1,y1=box;core=ndi.binary_erosion(gm,iterations=2)
        core&=~blue(groom)
        if core.sum()<25:core=gm
        pad=round(max(attached.shape[:2])*.3);t=np.pad(target,pad,mode="edge")
        best=None;nominal=attached.shape[0]/groom.shape[0]
        for ss in np.linspace(nominal*.82,nominal*1.18,19):
            w=max(4,round((x1-x0)*ss));hh=max(4,round((y1-y0)*ss))
            templ=cv2.resize(gray[y0:y1,x0:x1],(w,hh));m=cv2.resize(core[y0:y1,x0:x1].astype(np.uint8),(w,hh),interpolation=cv2.INTER_NEAREST)*255
            if w>t.shape[1] or hh>t.shape[0] or not m.any():continue
            out=cv2.matchTemplate(t,templ,cv2.TM_CCORR_NORMED,mask=m)
            out=np.nan_to_num(out,nan=-1,posinf=-1,neginf=-1)
            # Limit search around original matching framing.
            yy,xx=np.indices(out.shape);dx=xx-pad-x0*ss;dy=yy-pad-y0*ss
            permitted=(abs(dx)<attached.shape[1]*.17)&(abs(dy)<attached.shape[0]*.17)
            out[~permitted]=-1
            ix=np.unravel_index(np.argmax(out),out.shape);score=float(out[ix])-.015*abs(ss/nominal-1)
            if best is None or score>best[0]:best=(score,float(ss),np.array([ix[1]-pad-x0*ss,ix[0]-pad-y0*ss]))
        assert best is not None and best[0]>.65,(n,"hair registration failed")
        score,gs,gt=best;factor=gs*scale;offset=gt*scale+shift
        # Map raw isolated hair mask into native bald reference frame.
        # Preserve source hair beyond the bald crop; no clipped crown.
        padding=48
        mat=np.array([[factor,0,offset[0]+padding],[0,factor,offset[1]+padding]],float)
        size=(bald.shape[1]+2*padding,bald.shape[0]+2*padding)
        cx+=padding;top+=padding
        bald_canvas=np.pad(bald,((padding,padding),(padding,padding),(0,0)),mode="edge")
        reg=cv2.warpAffine(gm.astype(np.uint8),mat,size,flags=cv2.INTER_NEAREST)>0
        reg_rgb=cv2.warpAffine(groom,mat,size,flags=cv2.INTER_LINEAR)
        ribbon=cv2.warpAffine((blue(groom)&gm).astype(np.uint8),mat,size,flags=cv2.INTER_NEAREST)>0
        assert reg.sum()>100
        # Separate visible assembly evidence from independent geometry.
        amat=np.array([[scale,0,shift[0]+padding],[0,scale,shift[1]+padding]],float)
        attached_reg=cv2.warpAffine(attached,amat,size,flags=cv2.INTER_LINEAR)
        attached_fg=cv2.warpAffine(mask(attached).astype(np.uint8),amat,size,flags=cv2.INTER_NEAREST)>0
        rgb=attached_reg.astype(np.float32)/255.
        bald_rgb=bald_canvas.astype(np.float32)/255.
        skin_mask=np.pad(np.asarray(q["mask"],bool),padding,constant_values=False)
        chroma=rgb[:,:,0]-rgb[:,:,2]
        bald_chroma=bald_rgb[:,:,0]-bald_rgb[:,:,2]
        difference=np.linalg.norm(rgb-bald_rgb,axis=2)
        near=ndi.binary_dilation(reg,iterations=5)
        support=(chroma<.075)|blue(attached_reg)|((bald_chroma-chroma)>.045)
        certain=attached_fg&near&((~skin_mask)|(support&(difference>.06))|blue(attached_reg))
        uncertain=attached_fg&near&skin_mask&~certain
        assembly_mask=ndi.binary_closing(certain,iterations=1)&attached_fg
        Image.fromarray(np.uint8(assembly_mask)*255).save(O/(n+"_attached_mask.png"))
        Image.fromarray(np.uint8(uncertain)*255).save(O/(n+"_attached_uncertain.png"))
        Image.fromarray(attached_reg).save(O/(n+"_attached_registered.png"))
        Image.fromarray(np.uint8(reg)*255).save(O/(n+"_mask.png"))
        Image.fromarray(reg_rgb).save(O/(n+"_registered.png"))
        overlay=attached.copy()
        # Review in bald coordinate space (same as mesh projection).
        overlay=bald_canvas.copy();overlay[reg]=(.38*overlay[reg]+.62*reg_rgb[reg]).astype(np.uint8)
        pics.extend([(Image.fromarray(groom),n+" isolated"),(Image.fromarray(overlay),n+" registered on bald")])
        rad=math.radians(angle);axis=np.array([math.cos(rad),math.sin(rad),0.])
        views[n]={"a":angle,"h":h,"cx":cx,"top":top,"axis":axis,"mask":reg,"rgb":reg_rgb,"ribbon":ribbon,"distance":ndi.distance_transform_edt(~reg),"assembly_mask":assembly_mask,"assembly_uncertain":uncertain}
        A.setdefault("registration",{})[n]={"raw_native_size":list(groom.shape[:2][::-1]),"scale":factor,"offset":offset.tolist(),"masked_correlation_proxy":score,"portrait_landmark_median_px":err,"native_hair_pixels":int(gm.sum()),"registered_hair_pixels":int(reg.sum()),"padding_native_px":padding,"registered_area_vs_scaled_native":float(reg.sum()/max(1,gm.sum()*factor**2)),"attached_hair_candidate_pixels":int(assembly_mask.sum()),"attached_uncertain_pixels":int(uncertain.sum()),"attached_mask_is_estimated_not_ground_truth":True,"not_independent_camera_calibration":True}
    import cv2
    def bbox(m):
        yy,xx=np.where(m);return np.array([xx.min(),yy.min(),xx.max(),yy.max()],float)
    for n,sign in (("top",1),("underside",-1)):
        g=load("groom_"+n);b=load("bald_"+n);att=load("hair_head_"+n)
        gm=reviewed_groom_mask(g,n);bm=mask(b);am=mask(att)
        gb=bbox(gm);ab=bbox(am);bb=bbox(bm)
        gs=float(np.clip((ab[2]-ab[0])/max(1,gb[2]-gb[0]),.65,1.55))
        off=(ab[:2]+ab[2:])/2-gs*(gb[:2]+gb[2:])/2
        ss=float(b.shape[1]/att.shape[1]);oo=np.array([(b.shape[1]-att.shape[1]*ss)/2,(b.shape[0]-att.shape[0]*ss)/2])
        tf=np.array([[gs*ss,0,off[0]*ss+oo[0]],[0,gs*ss,off[1]*ss+oo[1]]],float)
        pm=cv2.warpAffine(gm.astype(np.uint8),tf,(b.shape[1],b.shape[0]),flags=cv2.INTER_NEAREST)>0
        lo=np.quantile(head[:,:2],.005,axis=0);hi=np.quantile(head[:,:2],.995,axis=0)
        sx=(bb[2]-bb[0])/max(.01,hi[0]-lo[0]);sy=(bb[3]-bb[1])/max(.01,hi[1]-lo[1])
        cx=(bb[0]+bb[2])/2-sx*(lo[0]+hi[0])/2
        cy=(bb[1]+bb[3])/2+sign*sy*(lo[1]+hi[1])/2
        envelope=ndi.binary_fill_holes(ndi.binary_closing(pm,iterations=3))
        polar[n]={"mask":pm,"distance":ndi.distance_transform_edt(~envelope),"sx":float(sx),"sy":float(sy),"cx":float(cx),"cy":float(cy),"sign":sign}
        Image.fromarray(np.uint8(pm)*255).save(O/(n+"_registered_mask.png"))
        Image.fromarray(np.uint8(envelope)*255).save(O/(n+"_envelope.png"))
        Image.fromarray(np.uint8(gm)*255).save(O/(n+"_native_mask.png"))
        pics.extend([(Image.fromarray(g),n+" isolated"),(Image.fromarray(np.uint8(pm)*255),n+" polar registered candidate")])
    montage(pics,"hair_registration_review.jpg");stage("source_registration")
    A["top_bottom_fit"]={"method":"nominal polar envelope, source bald bbox to actual mesh projection","parameters":{n:{k:v for k,v in p.items() if k not in ("mask","distance")} for n,p in polar.items()},"camera_calibration_verified":False}
    # Opposing views of a hollow hairstyle are visibility observations,
    # not identical opaque full-object silhouettes. A rear braid must not
    # be removed because the front has an empty face opening.
    step=.006
    # Derive domain from all four padded observed projections, including
    # hair extending above the bald head. Limit only pathological bounds.
    bounds={}
    for n,v in views.items():
        yy,xx=np.where(v["mask"])
        u=(xx-v["cx"])/v["h"];z=1-(yy-v["top"])/v["h"]
        sign=1 if n in ("front","left90") else -1
        bounds[n]=(float((u*sign).min()),float((u*sign).max()),float(z.min()),float(z.max()))
    def grid_range(lo,hi,limit):
        assert hi-lo>.05 and hi-lo<limit,(lo,hi,"invalid registered extent")
        return np.arange(lo-.025,hi+.025+step,step)
    xs=grid_range(min(bounds[n][0] for n in ("front","back")),max(bounds[n][1] for n in ("front","back")),1.6)
    ys=grid_range(min(bounds[n][0] for n in ("left90","right90")),max(bounds[n][1] for n in ("left90","right90")),1.8)
    zs=grid_range(min(v[2] for v in bounds.values()),max(v[3] for v in bounds.values()),1.9)
    A["unclipped_domain"]={n:list(b) for n,b in bounds.items()}
    X,Y,Z=np.meshgrid(xs,ys,zs,indexing="ij",sparse=True)
    shape=(len(xs),len(ys),len(zs))
    distances={}
    for n,v in views.items():
        px=np.broadcast_to(v["cx"]+v["h"]*(X*v["axis"][0]+Y*v["axis"][1]),shape)
        py=np.broadcast_to(v["top"]+(1-Z)*v["h"],shape)
        distances[n]=ndi.map_coordinates(v["distance"],[py,px],order=1,mode="constant",cval=100.).astype(np.float32)
    # Estimate the near/far dividing plane from the measured scalp by
    # height, rather than a fixed front/back split for every head.
    mids=[]
    for z0 in zs:
        sample=head[abs(head[:,2]-z0)<.035,1]
        mids.append(float((np.quantile(sample,.05)+np.quantile(sample,.95))/2) if len(sample)>20 else np.nan)
    mids=np.array(mids);valid=np.isfinite(mids);assert valid.sum()>5
    mids=ndi.gaussian_filter1d(np.interp(zs,zs[valid],mids[valid]),2)
    front=Y<=mids[None,None,:]
    left=X>=0
    fb=np.where(front,distances["front"],distances["back"])
    lr=np.where(left,distances["left90"],distances["right90"])
    other=np.where(left,distances["right90"],distances["left90"])
    # Require two corresponding near-side views. The opposing silhouette
    # supplies a soft constraint rather than cutting out occluded locks.
    # Use the primary view as hard evidence; opposite generated views
    # are not exact camera projections. Restrict to measured polar envelope
    # where supported, and never generate the empty central front aperture.
    occ=(fb<=1.35)&(lr<=1.8)&(other<=6.)
    # Remove anterior face-opening columns even if rear coverage exists.
    occ &= ~(front & (distances["front"]>1.35))
    A["front_aperture_preserved"]=True
    before_polar=int(occ.sum())
    polar_support=np.ones(shape[:2],bool)
    for n,pv in polar.items():
        xx,yy=np.meshgrid(xs,ys,indexing="ij")
        px=pv["cx"]+pv["sx"]*xx;py=pv["cy"]-pv["sign"]*pv["sy"]*yy
        dd=ndi.map_coordinates(pv["distance"],[py,px],order=1,mode="constant",cval=100.)
        polar_support&=dd<=8.
    trial=occ&polar_support[:,:,None]
    ratio=float(trial.sum()/max(1,before_polar))
    if ratio>=.85:occ=trial
    A["polar_geometry_constraint"]={"candidate_retained_fraction":ratio,"applied":ratio>=.85,"tolerance_native_px":8,"nominal_registration_only":True}
    # Rounded cross-sections derived independently at each height.
    # Rectangular visual hulls are not realistic hair. Fit a smooth family
    # of cross sections; select with source-projection overlap, not volume
    # retention. Preserve short locks and the measured front opening.
    base_occ=occ.copy()
    levels=[]
    for k,z in enumerate(zs):
        ii,jj=np.where(base_occ[:,:,k])
        levels.append([float(xs[ii].min()),float(xs[ii].max()),float(ys[jj].min()),float(ys[jj].max())] if len(ii)>8 else [np.nan]*4)
    levels=np.array(levels);ok=np.isfinite(levels[:,0]);assert ok.sum()>10
    for j in range(4):
        levels[:,j]=ndi.gaussian_filter1d(np.interp(zs,zs[ok],levels[ok,j]),1.8)
    mx=(levels[:,0]+levels[:,1])/2;my=(levels[:,2]+levels[:,3])/2
    rx=np.maximum(step,(levels[:,1]-levels[:,0])/2);ry=np.maximum(step,(levels[:,3]-levels[:,2])/2)
    nx=abs((X-mx[None,None,:])/rx[None,None,:]);ny=abs((Y-my[None,None,:])/ry[None,None,:])
    # Compare opposite source masks in identical world-coordinate grids.
    # Opaque isolated hair has identical opposing projections after mirror.
    # Disagreement is retained as an explicit source limitation.
    expected={"front":distances["front"][:,0,:]<=.5,"back":distances["back"][:,0,:]<=.5,"left90":distances["left90"][0,:,:]<=.5,"right90":distances["right90"][0,:,:]<=.5}
    def jacc(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
    consistency={}
    for a,b in (("front","back"),("left90","right90")):
        j=jacc(expected[a],expected[b])
        consistency[a+"_"+b]={"source_iou":j,"max_possible_min_iou_bound":(1+j)/2,"not_a_quality_pass":True}
    A["opposite_source_consistency"]=consistency
    def fit_score(q):
        f=q.any(axis=1);l=q.any(axis=0)
        p=q.any(axis=2)
        scores={n:jacc(f if n in ("front","back") else l,v) for n,v in expected.items()}
        # Use independently registered polar outer envelopes as soft evidence.
        pp=[]
        xx,yy=np.meshgrid(xs,ys,indexing="ij")
        for v in polar.values():
            dd=ndi.map_coordinates(v["distance"],[v["cy"]-v["sign"]*v["sy"]*yy,v["cx"]+v["sx"]*xx],order=1,mode="constant",cval=100.)
            pp.append(jacc(p,dd<=2.))
        return .65*float(np.mean(list(scores.values())))+.35*float(np.mean(pp)),scores,pp
    # Preserve source evidence; require at least 90% of baseline side
    # projection accuracy while reducing excessive rectangular corners.
    baseline,bscores,bpolar=fit_score(base_occ);trials=[];best=base_occ;bestval=baseline
    for exponent in (2.,2.5,3.,4.):
        for expand in (1.03,1.12):
            rounded=(nx/expand)**exponent+(ny/expand)**exponent<=1.
            q=base_occ & rounded
            # Thin hanging locks are governed by source rather than skull ellipse.
            q|=base_occ & (Z<.38)
            score,scores,ps=fit_score(q)
            eligible=all(scores[n]>=bscores[n]-.035 for n in ("left90","right90"))
            trials.append({"exponent":exponent,"expand":expand,"score":score,"horizontal":scores,"polar":ps,"eligible":eligible})
            if eligible and score>bestval:best=q;bestval=score
    occ=best
    A["rounded_cross_sections"]={"baseline_score":baseline,"selected_score":bestval,"accepted":bestval>baseline,"trials":trials,"source_projection_proxy_only":True}
    del distances,fb,lr,other,nx,ny,base_occ
    A["visibility_hull"]={"method":"near hemisphere front/back and lateral intersection; bounded opposite lateral tolerance","independent_depth_inferred":True,"near_view_tolerance_native_px":[1.35,1.8],"opposite_lateral_tolerance_native_px":6.}
    idx=np.argwhere(occ);assert len(idx)>200,"insufficient four-view groom hull"
    points=np.column_stack((xs[idx[:,0]],ys[idx[:,1]],zs[idx[:,2]]))
    # Remove genuine skin volume; keep narrow root attachment only.
    clearance=np.array([signed(neutral,p) for p in points])
    keep=clearance>=.003
    occ[:]=False;idx=idx[keep];occ[tuple(idx.T)]=True
    lab,_=ndi.label(occ);counts=np.bincount(lab.ravel());counts[0]=0
    occ=np.isin(lab,np.flatnonzero(counts>=25));assert occ.sum()>200
    A["hull"]={"voxel_pitch_head_units":step,"outside_skin_voxels":int(occ.sum()),"native_views_used":list(views),"independent_top_bottom_fit":False,"hidden_volume_inferred":True}
    # Partition actual hull by anatomically registered spatial regions.
    # These are first-pass locks, not yet individually traced braid fibers.
    # Classify ribbon only where blue pixels are observed on rear or sides.
    label=np.zeros(occ.shape,np.uint8)
    ijk=np.argwhere(occ);p=np.column_stack((xs[ijk[:,0]],ys[ijk[:,1]],zs[ijk[:,2]]))
    x,y,z=p.T;tag=np.ones(len(p),np.uint8)
    # Independent crown, front fringe, lateral locks, rear/braid and nape.
    tag[(y<-.045)&(z>.58)&(z<.97)]=np.where(x[(y<-.045)&(z>.58)&(z<.97)]<0,2,3)
    lateral=(abs(x)>.10)&(y<.12)&(z<.70)
    tag[lateral]=np.where(x[lateral]<0,4,5)
    rear=(y>.055)&(z<.80);tag[rear]=6
    braid=(y>.02)&(z>.58)&(z<.85)&(abs(x)>.10);tag[braid]=np.where(x[braid]<0,7,8)
    bun=(y>.20)&(z>.36)&(z<.69);tag[bun]=9
    tag[(y>.10)&(z<.44)]=10
    ribbonvotes=np.zeros(len(p),int)
    for n in ("back","left90","right90"):
        v=views[n];px=v["cx"]+(p@v["axis"])*v["h"];py=v["top"]+(1-z)*v["h"]
        hit=ndi.map_coordinates(v["ribbon"].astype(float),[py,px],order=0,mode="constant",cval=0)>.5
        ribbonvotes+=hit
    tag[(ribbonvotes>=2)&(y>.09)]=11
    label[tuple(ijk.T)]=tag
    names={1:"crown",2:"fringe_L",3:"fringe_R",4:"sideburn_L",5:"sideburn_R",6:"rear_base",7:"braid_L",8:"braid_R",9:"bun",10:"nape",11:"ribbon"}
    # Shared image atlas contains registered, genuine source pixels. For
    # hidden triangles nearest measured mask sample is an inferred fill.
    tile=512;atlas=Image.new("RGB",(tile*2,tile*2))
    order=list(views)
    for j,n in enumerate(order):
        v=views[n];rgb=v["rgb"].copy();_,ni=ndi.distance_transform_edt(~v["mask"],return_indices=True)
        rgb[~v["mask"]]=rgb[ni[0][~v["mask"]],ni[1][~v["mask"]]]
        atlas.paste(Image.fromarray(rgb).resize((tile,tile),Image.Resampling.LANCZOS),(j%2*tile,j//2*tile))
    tex=O/"hair_native_projection_atlas.png";atlas.save(tex)
    im=bpy.data.images.load(str(tex.resolve()));im.pack()
    mat=bpy.data.materials.new("Hair native view atlas");mat.use_nodes=True
    bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.52
    node=mat.node_tree.nodes.new("ShaderNodeTexImage");node.image=im;mat.node_tree.links.new(node.outputs["Color"],bs.inputs["Base Color"]);mat.diffuse_color=(.43,.40,.37,1)
    parts=[];movable={}
    for k,name in names.items():
        region=label==k
        if region.sum()<20:
            A["parts"][name]={"generated":False,"voxels":int(region.sum())};continue
        # Smooth only narrow transition band; preserve fine locks.
        field=ndi.gaussian_filter(region.astype(np.float32),.65)
        if field.max()<=.35:continue
        vv,ff,_,_=marching_cubes(field,level=.35,spacing=(step,step,step),allow_degenerate=False)
        vv+=np.array([xs[0],ys[0],zs[0]])
        # Remove any skin penetration introduced by surface interpolation.
        moved=0
        for j,co in enumerate(vv):
            hit,normal,_,_=neutral.find_nearest(Vector(co))
            if hit is not None:
                d=float((Vector(co)-hit).dot(normal))
                if d<.0025:vv[j]=np.array(hit+normal*.0025);moved+=1
        mesh=bpy.data.meshes.new("Hair_"+name);mesh.from_pydata(vv.tolist(),[],ff.tolist());mesh.update()
        ob=bpy.data.objects.new("Character_hair_"+name,mesh);scene.collection.objects.link(ob);mesh.materials.append(mat)
        bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
        uv=mesh.uv_layers.new(name="Observed native projection")
        for poly in mesh.polygons:
            poly.use_smooth=True;normal=np.array(poly.normal)
            # Select closest-facing actual source; use adjacent masks where
            # the triangle is not observed in the nominal view.
            scores=[]
            for n,v in views.items():
                angle=math.radians(v["a"]);direction=np.array([math.sin(angle),-math.cos(angle),0.])
                co=np.array(poly.center);px=v["cx"]+co@v["axis"]*v["h"];py=v["top"]+(1-co[2])*v["h"]
                d=float(ndi.map_coordinates(v["distance"],[[py],[px]],order=1,mode="constant",cval=100.)[0])
                scores.append(float(normal@direction)-min(d,20)*.075)
            j=int(np.argmax(scores));v=views[order[j]];H,W=v["mask"].shape
            for li in poly.loop_indices:
                co=np.array(mesh.vertices[mesh.loops[li].vertex_index].co);px=v["cx"]+co@v["axis"]*v["h"];py=v["top"]+(1-co[2])*v["h"]
                u=np.clip((px+.5)/W,0.002,.998);t=np.clip((py+.5)/H,.002,.998)
                uv.data[li].uv=((j%2+u)/2,1-(j//2+t)/2)
        parts.append(ob);movable[ob.name]=name in ("fringe_L","fringe_R","sideburn_L","sideburn_R","nape","ribbon")
        A["parts"][name]={"generated":True,"voxels":int(region.sum()),"vertices":len(mesh.vertices),"faces":len(mesh.polygons),"clearance_adjusted_vertices":moved,"movable":movable[ob.name],"part_boundaries_inferred":True}
    assert len(parts)>=5,"insufficient separated groom components"
    stage("hair_meshes")
    # Save the candidate before any expensive motion tests.
    def export(name):
        bpy.ops.object.select_all(action="DESELECT")
        for ob in scene.objects:
            if ob.type in ("MESH","ARMATURE") and ob.name.startswith("Character_"):ob.select_set(True)
        bpy.ops.wm.save_as_mainfile(filepath=str((O/(name+".blend")).resolve()),copy=True,compress=True)
        bpy.ops.export_scene.gltf(filepath=str((O/(name+".glb")).resolve()),export_format="GLB",use_selection=True,export_morph=True,export_animations=True)
    export("hair_assembly_INCOMPLETE")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in parts:ob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str((O/"hair_only_static_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True,export_morph=False,export_animations=False)
    A["hair_only_asset"]="hair_only_static_INCOMPLETE.glb";save()
    # Static geometry stage is retained independently from motion.
    stage("static_candidate_exported")
    rigmod=runpy.run_path("tools/face-reconstruction/p398_volume.py")
    rig,chains=rigmod["rig"](parts,movable,scene);assert chains,"no movable locks with bone chains"
    frames=json.loads((F/"frames.json").read_text());clips=frames["clips"]
    # Sample all existing action peaks and a bounded range of sway.
    # Never mark root-adjacent or between-frame clearance as fully proven.
    base_frames=sorted(set([1]+[v["peak_frame"] for v in clips.values()]))
    def check(amplitude,all_poses=True):
        trials=[];worst=0
        fs=base_frames if all_poses else [1]
        for f in fs:
            scene.frame_set(f);tree=tree_for([skin],True)
            for sign in ((-1,0,1) if amplitude else (0,)):
                for name,(bones,_,_) in chains.items():
                    for j,b in enumerate(bones):rig.pose.bones[b].rotation_mode="XYZ";rig.pose.bones[b].rotation_euler=(0,0,sign*amplitude*(j+1)/3)
                bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get()
                count=0;tested=0;min_d=1.
                for ob in parts:
                    ev=ob.evaluated_get(dg);me=ev.to_mesh()
                    try:
                        # Deterministic subsampling for the candidate search;
                        # final inspection below is still a sampled proxy.
                        stride=max(1,len(me.vertices)//1600)
                        for vi in range(0,len(me.vertices),int(stride)):
                            v=me.vertices[vi]
                            d=signed(tree,ev.matrix_world@v.co);tested+=1;min_d=min(min_d,d);count+=d<-.0015
                    finally:ev.to_mesh_clear()
                worst=max(worst,count);trials.append({"frame":f,"direction":sign,"penetration_samples":int(count),"tested":tested,"minimum_signed_distance":min_d})
        return worst,trials
    safe=0.;motion=[];neutral_worst,neutral_checks=check(0.,False)
    # Correct neutral and expression contacts before amplitude search.
    # Use the evaluated skin for each pose, but do not push vertices
    # beyond a bounded displacement or claim continuous clearance.
    trees=[]
    for f in base_frames:
        scene.frame_set(f);bpy.context.view_layer.update();trees.append((f,tree_for([skin],True)))
    scene.frame_set(1)
    corrections={}
    for ob in parts:
        initial=np.array([tuple(v.co) for v in ob.data.vertices])
        changed=0;remaining=0
        for v in ob.data.vertices:
            p0=np.array(v.co);p=p0.copy()
            if signed(neutral,p)>.065:continue
            for _ in range(4):
                for f,tr in trees:
                    hit,n,_,d=tr.find_nearest(Vector(p))
                    if hit is None:continue
                    gap=float((Vector(p)-hit).dot(n))
                    if gap<.005:
                        q=np.array(hit+n*.005);delta=q-p0
                        p=p0+delta*min(1.,.020/max(1e-8,np.linalg.norm(delta)))
            if np.linalg.norm(p-p0)>1e-7:v.co=Vector(p);changed+=1
            if any(signed(tr,p)<-.0015 for _,tr in trees):remaining+=1
        ob.data.update();corrections[ob.name]={"adjusted_vertices":changed,"remaining_near_vertex_contacts":remaining,"max_displacement":float(np.max(np.linalg.norm(np.array([tuple(v.co) for v in ob.data.vertices])-initial,axis=1)))}
    A["contact_correction"]=corrections;save()
    zero_worst,zero_checks=check(0.,True)
    # Evaluate actual nonzero candidate motion over all sampled peaks,
    # retry smaller amplitude if one combined pose fails.
    worst,checks=zero_worst,zero_checks
    if zero_worst==0:
        for amp in (.035,.018,.008,.004):
            w,c=check(amp,True);motion.append({"amplitude":amp,"worst_penetration_samples":w,"checks":c})
            if w==0:safe=amp;worst,checks=w,c;break
    A["static_pose_clearance"]={"before_neutral":neutral_worst,"after_all_pose_peaks":zero_worst,"checks":zero_checks}
    for b in rig.pose.bones:b.rotation_euler=(0,0,0)
    rig["safe_sway_amplitude_proxy"]=safe
    A["motion"]={"chains":len(chains),"neutral_penetration_samples":neutral_worst,"candidate_trials":motion,"evaluated_pose_peak_checks":checks,"safe_sway_amplitude_proxy":safe,"continuous_collision_verified":False,"all_pose_peak_samples_clear":worst==0}
    # Preserve existing action frame definitions and add named sway ranges.
    frame=max(v["end_frame"] for v in clips.values())+2
    for name,sign in (("hair_sway_L",-1),("hair_sway_R",1)):
        clips[name]={"start_frame":frame,"peak_frame":frame+6,"end_frame":frame+12,"nonzero_motion":safe>0}
        scene.timeline_markers.new(name,frame=frame)
        for _,(bones,_,_) in chains.items():
            for j,bn in enumerate(bones):
                b=rig.pose.bones[bn];b.rotation_mode="XYZ"
                for f,amp in ((frame,0),(frame+6,sign*safe),(frame+12,0)):
                    b.rotation_euler=(0,0,amp*(j+1)/3);b.keyframe_insert(data_path="rotation_euler",frame=f)
        frame+=14
    scene.frame_end=frame;scene.frame_set(1);(O/"frames.json").write_text(json.dumps(frames,indent=2))
    stage("hair_rig_trial")
    # Actual Blender renders with a separate hair-only mask. Compare only
    # registered observed horizontal silhouettes, not fabricated obliques.
    cam=scene.camera;scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.display.shading.background_type="WORLD";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.display.shading.show_specular_highlight=False
    def render(name,a,e=0,flat=False,mask_material=False):
        c=Vector((0,0,.55));aa,ee=math.radians(a),math.radians(e)
        cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=1.40
        scene.display.shading.light="FLAT" if flat else "STUDIO";scene.display.shading.color_type="MATERIAL" if mask_material else ("SINGLE" if flat else "TEXTURE")
        scene.display.shading.single_color=(1.,1.,1.);scene.world.color=(0,0,0) if flat else (.13,.13,.13)
        scene.view_settings.view_transform="Standard";scene.render.image_settings.file_format="PNG" if flat else "JPEG";scene.render.image_settings.quality=94
        scene.render.filepath=str((O/name).resolve());bpy.ops.render.render(write_still=True);return Image.open(O/name).copy()
    pics=[];metrics={};diags=[]
    others=[o for o in scene.objects if o.type=="MESH" and o not in parts]
    hidden={o:o.hide_render for o in others}
    # Measure both isolated geometry and visible hair in the assembled
    # model. Black face occludes rear locks in front, as in the source.
    white=bpy.data.materials.new("P419 audit white");white.diffuse_color=(1,1,1,1)
    black=bpy.data.materials.new("P419 audit black");black.diffuse_color=(0,0,0,1)
    for n,v in views.items():
        pics.append((render("assembled_"+n+".jpg",v["a"]),n+" assembly"))
        for ob in others:ob.hide_render=True
        try:isolated=np.asarray(render("hair_isolated_mask_"+n+".png",v["a"],flat=True).convert("RGB")).max(axis=2)>127
        finally:
            for ob,state in hidden.items():ob.hide_render=state
        original={ob:list(ob.data.materials) for ob in parts+others}
        try:
            for ob,ms in original.items():
                for j in range(len(ms)):ob.data.materials[j]=white if ob in parts else black
            got=np.asarray(render("hair_mask_"+n+".png",v["a"],flat=True,mask_material=True).convert("RGB")).max(axis=2)>127
        finally:
            for ob,ms in original.items():
                for j,m in enumerate(ms):ob.data.materials[j]=m
        k=1.40*v["h"]/512;tr=(k,0,v["cx"]-k*256,0,k,v["top"]+(1-.55)*v["h"]-k*256)
        expected=np.asarray(Image.fromarray(np.uint8(v["mask"])*255).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        att=np.asarray(Image.fromarray(np.uint8(v["assembly_mask"])*255).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        iou=float((isolated&expected).sum()/max(1,(isolated|expected).sum()))
        aiou=float((got&att).sum()/max(1,(got|att).sum()))
        for obs,ref,title,score in ((isolated,expected,"isolated",iou),(got,att,"attached proxy",aiou)):
            diag=np.zeros((512,512,3),np.uint8);diag[obs&ref]=[185,185,185];diag[ref&~obs]=[255,65,65];diag[obs&~ref]=[65,155,255]
            diags.append((Image.fromarray(diag),n+" "+title+" %.1f%%"%(100*score)))
        metrics[n]={"iou":iou,"isolated_iou":iou,"attached_visible_iou_proxy":aiou,"registered_reference_proxy":True,"assembly_mask_not_ground_truth":True}
    for n,a,e in (("left45",45,0),("right45",315,0),("top",0,89),("under",0,-89)):
        pics.append((render("assembled_"+n+".jpg",a,e),n+" uncalibrated view"))
    polar_metrics={}
    for n,pv in polar.items():
        for ob in others:ob.hide_render=True
        try:got=np.asarray(render("hair_isolated_mask_"+n+".png",0,89.9*pv["sign"],flat=True).convert("RGB")).max(axis=2)>127
        finally:
            for ob,state in hidden.items():ob.hide_render=state
        kx=1.40*pv["sx"]/512;ky=1.40*pv["sy"]/512
        tr=(kx,0,pv["cx"]-kx*256,0,ky,pv["cy"]-ky*256)
        ref=np.asarray(Image.fromarray(np.uint8(pv["mask"])*255).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        score=float((got&ref).sum()/max(1,(got|ref).sum()))
        polar_metrics[n]={"iou_proxy":score,"nominal_uncalibrated":True}
        diag=np.zeros((512,512,3),np.uint8);diag[got&ref]=[185,185,185];diag[ref&~got]=[255,65,65];diag[got&~ref]=[65,155,255]
        diags.append((Image.fromarray(diag),n+" polar proxy %.1f%%"%(100*score)))
    A["polar_render_metrics"]=polar_metrics
    montage(pics,"hair_assembly_review.jpg");montage(diags,"hair_overlap_review.jpg")
    A["rendered_hair_iou"]=metrics
    scene.frame_set(1);export("complete_candidate_INCOMPLETE")
    A["status"]="review_only";A["checks"]={"four_horizontal_hair_iou_95":all(q["iou"]>=.95 for q in metrics.values()),"all_requested_parts":all(A["parts"].get(n,{}).get("generated",False) for n in names.values()),"sampled_nonzero_sway_clear":safe>0 and worst==0,"braid_fiber_geometry_verified":False,"top_bottom_registration_verified":False,"full_release_verified":False}
    A["checks"]["static_shape_stage_pass"]=A["checks"]["four_horizontal_hair_iou_95"] and A["checks"]["all_requested_parts"]
    A["checks"]["motion_stage_pass"]=A["checks"]["sampled_nonzero_sway_clear"]
    A["checks"]["attached_mask_proxy_95"]=all(q["attached_visible_iou_proxy"]>=.95 for q in metrics.values())
    A["checks"]["polar_proxy_95"]=all(q["iou_proxy"]>=.95 for q in polar_metrics.values())
    stage("hair_review_complete")
    print("P417_DIAGNOSTICS="+json.dumps({"parts":A["parts"],"hair_iou":metrics,"checks":A["checks"],"safe_sway":safe,"opposite_source_consistency":A["opposite_source_consistency"],"rounded_cross_sections":A["rounded_cross_sections"],"static_remaining":zero_worst},allow_nan=False),flush=True)
    if not all(A["checks"][n] for n in ("four_horizontal_hair_iou_95","all_requested_parts","sampled_nonzero_sway_clear","attached_mask_proxy_95","polar_proxy_95")):raise RuntimeError("P422 provisional hair quality gate failed; inspect actual rendered reviews")
try:main()
except Exception as e:
    A["error"]=str(e);save();traceback.print_exc();raise
