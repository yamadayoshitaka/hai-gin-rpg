"""P397 full portrait source / swept strand mesh. No independent hair images."""
import bpy,bmesh,math,os,json
import numpy as np
from pathlib import Path
from PIL import Image,ImageDraw,ImageFilter
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from scipy.interpolate import CubicSpline, PchipInterpolator
from mathutils import Vector
from mathutils.bvhtree import BVHTree
ROOT=Path("work/p397_ai")
def bbox(m):
    y,x=np.nonzero(m);return int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)
def register(views,headV,O,montage,D):
    out=[];audit={};pics=[]
    for n,v in views.items():
        im=Image.open(ROOT/(n+"_ai4x.png")).convert("RGB")
        m=np.asarray(Image.open(ROOT/(n+"_union.png")).convert("L"))>127
        assert m.any()
        # Native source face landmarks align identical facial features rather
        # than fitting crown height to a separately framed hair-only crop.
        d=D.get("hair_"+n,{});b=D.get("bald_"+n,{})
        if d.get("detected") and b.get("detected"):
            ids=[1,2,4,5,6,19,33,133,263,362,61,291,152,168]
            p=np.array(d["points"])[ids,:2]*4;q=np.array(b["points"])[ids,:2]
            pp=p-p.mean(axis=0);qq=q-q.mean(axis=0)
            scale=float(np.sum(pp*qq)/max(1,np.sum(pp*pp)))
            scale=float(np.clip(scale,.08,.60));off=q.mean(axis=0)-scale*p.mean(axis=0)
            method="matching face landmarks"
        else:
            crown=np.asarray(Image.open(ROOT/(n+"_crown.png")).convert("L"))>127
            x,y,X,Y=bbox(crown);scale=float(np.median(v["q"]["radius"][145:300])*2*1.10/max(1,X-x))
            off=np.array([v["cx"]-(x+X)/2*scale,v["q"]["top"]-.035*v["h"]-y*scale]);method="estimated crown alignment"
        # Remove confident exposed facial interior from the visible hair
        # target. Never treat a nose, cheek, lip or eye as a hair strand.
        # The original masks are retained as raw evidence.
        raw=m.copy();face=np.zeros(m.shape,bool)
        fd=d
        mirrored=False
        if not fd.get("detected") and n=="left90" and D.get("hair_right90",{}).get("detected"):
            fd=D["hair_right90"];mirrored=True
        if fd.get("detected"):
            pp=np.array(fd["points"],float)[:,:2]*4
            if mirrored:
                pp[:,0]=(im.width-1)-pp[:,0]*(im.width/(4*fd["size"][0]))
                pp[:,1]*=im.height/(4*fd["size"][1])
            oval=[10,338,297,332,284,251,389,356,454,323,361,288,397,365,379,378,400,377,152,148,176,149,150,136,172,58,132,93,234,127,162,21,54,103,67,109]
            pic=Image.new("L",im.size);draw=ImageDraw.Draw(pic);draw.polygon([tuple(p) for p in pp[oval]],fill=255)
            face=ndi.binary_erosion(np.asarray(pic)>0,iterations=max(3,round(im.height*.022)))
            # Forehead and lateral cheeks may actually be overlapped by
            # hair. Protect only the central observed face interior.
            xx,yy=np.meshgrid(np.arange(im.width),np.arange(im.height))
            eye_y=float(np.mean(pp[[33,133,263,362],1]));chin_y=float(pp[152,1])
            face&=(yy>eye_y-im.height*.025)&(yy<chin_y+im.height*.005)
            if n=="front":
                xlo,xhi=sorted([pp[33,0],pp[263,0]])
                face&=(xx>xlo+im.width*.035)&(xx<xhi-im.width*.035)
            # In profile, narrow exclusion to nose/mouth/front cheek;
            # leave the ear-side lock and its actual overlap measurable.
            elif n in ("left90","right90"):
                nose=pp[1,0];jaw=pp[152,0];mid=float(np.median(pp[oval,0]))
                face&=(xx<mid if nose<mid else xx>mid)
        reviewed=np.zeros(m.shape,bool)
        for label in ("fringe_left","fringe_right","sideburn_left","sideburn_right","sideburn_check","ear_cover","nape"):
            pp=ROOT/(n+"_"+label+".png")
            if pp.is_file():reviewed|=np.asarray(Image.open(pp).convert("L"))>127
        audit_ai=json.loads((ROOT/"ai_audit.json").read_text())
        if audit_ai.get("manual_original_boundary_hints"):
            face&=~reviewed
        m=ndi.binary_closing(raw&~face,iterations=3)
        m&=~face
        out.append({"name":n,"angle":v["a"],"rgb":np.asarray(im),"mask":m,"clean_mask":m,"face_exclusion":face,"scale":scale,"offset":off,"registration_method":method})
        audit[n]={"scale":scale,"offset":off.tolist(),"method":method,"face_pixels_removed":int((raw&face).sum()),"mirrored_face_exclusion":mirrored}
        Image.fromarray(m.astype(np.uint8)*255).save(O/("p399_clean_"+n+".png"))
        pics.append((im,n+" full portrait"))
    assert all(n in audit for n in ("front","left90","right90","back"))
    (O/"p397_registration.json").write_text(json.dumps(audit,indent=2));montage(pics,"p397_original_views.jpg")
    return out
def build(headV,headF,skin,hairdata,views,mesh,material,O,montage,lm3,ear_faces):
    data={d["name"]:d for d in hairdata}
    parts=[];movable={};records={};guide_images=[]
    tree=BVHTree.FromPolygons([skin.matrix_world@v.co for v in skin.data.vertices],[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    scalp=BVHTree.FromPolygons([Vector(v) for v in headV],headF,all_triangles=False)
    ztop=float(headV[:,2].max());center=np.median(headV[(headV[:,2]>.64)&(headV[:,2]<.94)],axis=0)
    eye=float(np.mean(lm3[[33,133,263,362],2]));chin=float(lm3[152,2]);forehead=float(lm3[10,2])
    pal=[]
    for n in data:
        im=data[n]["rgb"];m=np.asarray(Image.open(ROOT/(n+"_crown.png")).convert("L"))>127
        pal.extend(im[m][::max(1,int(m.sum()/2000))].tolist())
    pal=np.asarray(pal,float);assert len(pal)>20
    # Prefer interior bright hair samples; do not treat the dark background
    # or the baked facial shadow as the base hair albedo.
    lum=pal.mean(axis=1);good=pal[(lum>=np.quantile(lum,.55))&(lum<=np.quantile(lum,.94))]
    med=np.median(good,axis=0);lo,hi=np.quantile(lum,[.15,.85])
    # Neutral source-derived base color and fine longitudinal fiber UV.
    # No projected broad baked shadow or independent texture image.
    size=2048;u=np.arange(size,dtype=np.float32)[None,:]/size;t=np.arange(size,dtype=np.float32)[:,None]/size
    # Reference palette and procedural fine fibers. The same longitudinal
    # parameterization drives an exported tangent-space normal map.
    fiber=5*np.sin(2*np.pi*(76*u+.13*np.sin(7*t)))+2.8*np.sin(2*np.pi*(173*u+.1*np.cos(5*t)))
    tex=np.uint8(np.clip(med[None,None,:]+(fiber+(-11+22*t+5*np.sin(np.pi*t)))[:,:,None],0,255))
    texpath=O/"p397_fiber.png";Image.fromarray(tex).save(texpath)
    mat=material("P397 source sampled hair fibers",tuple((med/255).tolist()))
    bs=mat.node_tree.nodes.get("Principled BSDF");tx=mat.node_tree.nodes.new("ShaderNodeTexImage");tx.image=bpy.data.images.load(str(texpath.resolve()));tx.image.pack()
    mat.node_tree.links.new(tx.outputs["Color"],bs.inputs["Base Color"]);bs.inputs["Roughness"].default_value=.48
    def attach_normal(mat0,height,name):
        gy,gx=np.gradient(height.astype(np.float32))
        nx=-gx*.045;ny=gy*.045;nz=np.ones_like(nx)
        norm=np.sqrt(nx*nx+ny*ny+nz*nz)
        rgb=np.uint8(np.clip((np.stack((nx,ny,nz),axis=2)/norm[:,:,None]*.5+.5)*255,0,255))
        p=O/(name+"_normal.png");Image.fromarray(rgb).save(p)
        nodes=mat0.node_tree.nodes;links=mat0.node_tree.links
        im=bpy.data.images.load(str(p.resolve()));im.colorspace_settings.name="Non-Color";im.pack()
        nt=nodes.new("ShaderNodeTexImage");nt.image=im
        nm=nodes.new("ShaderNodeNormalMap");nm.space="TANGENT";nm.inputs["Strength"].default_value=.8
        links.new(nt.outputs["Color"],nm.inputs["Color"]);links.new(nm.outputs["Normal"],nodes.get("Principled BSDF").inputs["Normal"])
    attach_normal(mat,fiber,"p398_bundle")
    # Separate front/side lock palettes from their original image regions,
    # including the pale hair whose color resembles facial skin.
    def lock_material(label, source_mask=None):
        # The central fringe owns paths extracted from the measured left
        # and right fringe. It does not require a separately labelled image.
        if source_mask is not None:
            mask=np.asarray(source_mask,bool).copy()
        else:
            path=ROOT/("front_"+label+".png")
            if not path.is_file():
                raise FileNotFoundError(str(path))
            mask=np.asarray(Image.open(path).convert("L"))>127
        mask&=~data["front"]["face_exclusion"]
        pix=data["front"]["rgb"][mask].astype(float)
        if len(pix)<20:return mat
        ll=pix.mean(axis=1);keep=(ll>=np.quantile(ll,.25))&(ll<=np.quantile(ll,.95))
        rgb=np.median(pix[keep],axis=0)
        # Sample real row-wise tones, suppress sharp face-shadow changes.
        im=data["front"]["rgb"];rows=np.flatnonzero(mask.any(axis=1));vals=[]
        for y in rows:vals.append(float(np.median(im[y][mask[y]].mean(axis=1))))
        tones=np.interp(np.linspace(rows[0],rows[-1],size),rows,vals)
        tones=ndi.gaussian_filter1d(tones,12)-float(rgb.mean())
        col=np.uint8(np.clip(rgb[None,None,:]+(fiber+np.clip(tones[:,None],-25,25)*.55-9+18*t)[:,:,None],0,255))
        path=O/("p399_"+label+"_color.png");Image.fromarray(col).save(path)
        m0=mat.copy();m0.name="P399 "+label+" original color"
        for nd in m0.node_tree.nodes:
            if nd.type=="TEX_IMAGE" and nd.image and nd.image.name.endswith("p397_fiber.png"):
                nd.image=bpy.data.images.load(str(path.resolve()));nd.image.pack()
        return m0
    if "Anisotropic IOR Level" in bs.inputs:bs.inputs["Anisotropic IOR Level"].default_value=.55
    elif "Anisotropic" in bs.inputs:bs.inputs["Anisotropic"].default_value=.55
    def axis_for(n):
        a=math.radians(data[n]["angle"]);return np.array([math.cos(a),math.sin(a),0.]),np.array([math.sin(a),-math.cos(a),0.])
    def coord(n,x,y):
        d=data[n];v=views[n]
        return (x*d["scale"]+d["offset"][0]-v["cx"])/v["h"],1-(y*d["scale"]+d["offset"][1]-v["q"]["top"])/v["h"]

    # Estimate actual source ear visibility from paired native bald/hairy
    # images in the same coordinate system. An anatomical patch supplies a
    # search region only, not a prescribed exposed fraction or fixed ear shape.
    ear_data={};ear_report={};ear_pics=[]
    def native_project(n,xyz):
        ax,dr=axis_for(n);vv=views[n]
        p=np.asarray(xyz,float)
        return np.stack((vv["cx"]+(p@ax)*vv["h"],vv["q"]["top"]+(1-p[...,2])*vv["h"]),axis=-1)
    for n,side in (("left90","R"),("right90","L")):
        hd=data[n];vv=views[n];rgb=np.asarray(vv["q"]["rgb"],float);H,W=rgb.shape[:2]
        fs=ear_faces.get(side,[])
        roi_img=Image.new("L",(W,H));drw=ImageDraw.Draw(roi_img)
        if not len(fs):
            ear_report[n]={"status":"missing_anatomical_region","reliable":False};continue
        pp=native_project(n,headV)
        for face in fs:drw.polygon([tuple(pp[j]) for j in face],fill=255)
        roi=np.asarray(roi_img)>0
        roi=ndi.binary_dilation(roi,iterations=2)&vv["q"]["mask"]
        if roi.sum()<12:
            ear_report[n]={"status":"insufficient_native_ear_pixels","reliable":False,"native_pixels":int(roi.sum())};continue
        # Transfer hairy original into bald native coordinates, never use
        # upscaled pixels as independent observations.
        raw=np.asarray(Image.open(ROOT/(n+"_original.png")).convert("RGB"),float)
        yy,xx=np.indices((H,W),dtype=float);px=(xx-hd["offset"][0])/(hd["scale"]*4);py=(yy-hd["offset"][1])/(hd["scale"]*4)
        valid=(px>=0)&(px<raw.shape[1]-1)&(py>=0)&(py<raw.shape[0]-1)
        aligned=np.stack([ndi.map_coordinates(raw[:,:,k],[py,px],order=1,mode="nearest") for k in range(3)],axis=2)
        # Native structural registration: compare gradients of the
        # approximate pinna search region with the original hairy image.
        # A weak or ambiguous peak must remain unverified.
        def gradients(im):
            gy,gx=np.gradient(ndi.gaussian_filter(im.mean(axis=2),.7))
            return gx,gy
        gx,gy=gradients(rgb);ax0,ay0=gradients(aligned)
        mag=np.hypot(gx,gy);edge=ndi.binary_erosion(roi)&(mag>=np.quantile(mag[roi],.50))
        ey,ex=np.where(edge)
        if len(ex)<12:ey,ex=np.where(roi)
        g0=np.r_[gx[ey,ex],gy[ey,ex]];norm0=np.linalg.norm(g0)
        cx0=float(ex.mean());cy0=float(ey.mean());span=max(3,int(round(vv["h"]*.12)))
        trials=[]
        for ss in (.85,.925,1.,1.075,1.15):
            X0=cx0+(ex-cx0)*ss;Y0=cy0+(ey-cy0)*ss
            for dx in range(-span,span+1):
                for dy in range(-span,span+1):
                    X=X0+dx;Y=Y0+dy
                    if np.any((X<1)|(X>W-2)|(Y<1)|(Y>H-2)):continue
                    g=np.r_[ndi.map_coordinates(ax0,[Y,X],order=1),ndi.map_coordinates(ay0,[Y,X],order=1)]
                    corr=float(g@g0/max(1e-6,np.linalg.norm(g)*norm0))
                    trials.append((corr-.015*(abs(dx)+abs(dy))/span-.05*abs(ss-1),corr,ss,dx,dy))
        trials.sort(reverse=True)
        score,corr,ss,dx,dy=trials[0] if trials else (0.,0.,1.,0,0)
        others=[q[0] for q in trials if abs(q[3]-dx)+abs(q[4]-dy)>=max(3,span*.45)]
        margin=float(score-max(others)) if others else 0.
        local_ok=bool(corr>=.42 and margin>=.025 and len(ex)>=12 and abs(dx)<span and abs(dy)<span)
        alignment={"correlation":corr,"peak_margin":margin,"shift_native_px":[dx,dy],"scale":ss,"accepted":local_ok}
        if local_ok:
            X=cx0+(xx-cx0)*ss+dx;Y=cy0+(yy-cy0)*ss+dy
            px=(X-hd["offset"][0])/(hd["scale"]*4);py=(Y-hd["offset"][1])/(hd["scale"]*4)
            valid=(px>=0)&(px<raw.shape[1]-1)&(py>=0)&(py<raw.shape[0]-1)
            aligned=np.stack([ndi.map_coordinates(raw[:,:,k],[py,px],order=1,mode="nearest") for k in range(3)],axis=2)
        # Learn skin and hair chromaticity from this character/view. The
        # paired bald ear is skin evidence; the interior crown is hair.
        crown=np.asarray(Image.open(ROOT/(n+"_crown.png")).convert("L"))>127
        crown=ndi.binary_erosion(crown,iterations=5)
        rawc=ndi.zoom(crown.astype(float),(raw.shape[0]/crown.shape[0],raw.shape[1]/crown.shape[1]),order=0)>.5
        if rawc.shape!=raw.shape[:2]:rawc=np.asarray(Image.fromarray(crown.astype(np.uint8)*255).resize((raw.shape[1],raw.shape[0]),Image.Resampling.NEAREST))>127
        def features(x):
            x=np.asarray(x,float);total=np.maximum(x.sum(axis=-1,keepdims=True),1)
            return np.concatenate((x/total*150,x.mean(axis=-1,keepdims=True)*.35),axis=-1)
        s=features(rgb[roi]);h=features(raw[rawc])
        if len(h)<12:
            ear_report[n]={"status":"insufficient_hair_palette","reliable":False};continue
        sc=np.median(s,axis=0);hc=np.median(h,axis=0)
        sd=np.maximum(np.median(abs(s-sc),axis=0)*1.4826,2.5);hh=np.maximum(np.median(abs(h-hc),axis=0)*1.4826,2.5)
        feat=features(aligned);dist_skin=np.sqrt(np.mean(((feat-sc)/sd)**2,axis=-1));dist_hair=np.sqrt(np.mean(((feat-hc)/hh)**2,axis=-1))
        # Compare native local anatomy, independently of palette. Ear
        # cartilage gradients are a positive observation when they agree
        # across the two sources after registration. Hair-over-ear is not
        # a default label for unmatched pixels.
        def local_stats(x,y,sigma=1.6):
            mx=ndi.gaussian_filter(x,sigma);my=ndi.gaussian_filter(y,sigma)
            vx=np.maximum(ndi.gaussian_filter(x*x,sigma)-mx*mx,0.)
            vy=np.maximum(ndi.gaussian_filter(y*y,sigma)-my*my,0.)
            corr=(ndi.gaussian_filter(x*y,sigma)-mx*my)/np.sqrt(np.maximum(vx*vy,1e-6))
            return np.clip(corr,-1,1),np.sqrt(vx),np.sqrt(vy)
        gray0=rgb.mean(axis=2);gray1=aligned.mean(axis=2)
        local_corr,texture0,texture1=local_stats(gray0,gray1)
        g1x,g1y=gradients(aligned)
        grad_agree=ndi.gaussian_filter(gx*g1x+gy*g1y,1.4)/np.sqrt(np.maximum(ndi.gaussian_filter(gx*gx+gy*gy,1.4)*ndi.gaussian_filter(g1x*g1x+g1y*g1y,1.4),1e-6))
        structure=(local_corr>.48)&(grad_agree>.40)&(texture0>2.)&(texture1>2.)
        # Transfer actual skin palette using high-confidence structurally
        # matched points, compensating exposure changes between cells.
        matched=roi&valid&structure if local_ok else np.zeros_like(roi)
        if matched.sum()>=12:
            shift=np.median((feat-features(rgb))[matched],axis=0)
            paired=np.sqrt(np.mean(((feat-features(rgb)-shift)/np.maximum(sd,3.))**2,axis=-1))
            skin_transfer=np.sqrt(np.mean(((feat-(sc+shift))/sd)**2,axis=-1))
        else:
            shift=np.zeros(4);paired=np.full(roi.shape,99.);skin_transfer=dist_skin
        # Use independent SAM hair-region evidence only in conjunction
        # with appearance. A fixed character hint is not proof of hair.
        sam=np.asarray(Image.open(ROOT/(n+"_union.png")).convert("L"))>127
        sam_here=ndi.map_coordinates(sam.astype(float),[py*4,px*4],order=1,mode="constant",cval=0)
        candidate=roi&valid
        seed_skin=candidate&(((skin_transfer+.65<dist_hair)&(skin_transfer<3.0))|(matched&(paired<2.4)))
        seed_hair=candidate&(dist_hair+.65<skin_transfer)&(dist_hair<3.0)&(sam_here>.80)&~matched
        # Propagate confident seeds only through compatible native pixels;
        # competing/unsupported pixels remain unknown.
        allow_skin=candidate&(skin_transfer<3.5)&((paired<2.4)|(skin_transfer+.15<dist_hair))&~seed_hair
        allow_hair=candidate&(dist_hair<3.0)&(sam_here>.8)&(dist_hair+.25<skin_transfer)&~matched&~seed_skin
        skin_region=ndi.binary_propagation(seed_skin,mask=allow_skin|seed_skin)
        hair_region=ndi.binary_propagation(seed_hair,mask=allow_hair|seed_hair)
        exposed=skin_region&~hair_region
        covered=hair_region&~skin_region
        alignment["structural_skin_seed_pixels"]=int(matched.sum())
        alignment["skin_color_transfer"]=shift.tolist()
        alignment["native_skin_seed_pixels"]=int(seed_skin.sum())
        alignment["native_hair_seed_pixels"]=int(seed_hair.sum())
        # Source registration based on crown only is not independent ear evidence.
        registered=local_ok or hd.get("registration_method")=="matching face landmarks"
        decided=exposed|covered;fraction=float(decided.sum()/max(1,roi.sum()))
        reliable=bool(registered and fraction>=.65 and roi.sum()>=20)
        ear_data[n]={"roi":roi,"exposed":exposed,"covered":covered,"reliable":reliable,"side":side}
        known=int(decided.sum());ear_report[n]={"status":"measured_proxy" if reliable else "insufficient_source_evidence","reliable":reliable,"side":side,"native_ear_search_pixels":int(roi.sum()),"native_visible_skin_pixels":int(exposed.sum()),"native_hair_pixels":int(covered.sum()),"native_undecided_pixels":int(roi.sum()-known),"decided_fraction":fraction,"source_visible_fraction_of_decided":float(exposed.sum()/max(1,known)),"registration":hd.get("registration_method"),"local_registration":alignment,"anatomical_region_is_approximate":True,"native_ear_bbox":list(bbox(roi)),"source_bald_skin_palette":sc.tolist(),"source_hair_palette":hc.tolist()}
        rgb8=np.uint8(np.clip(aligned,0,255));overlay=rgb8.copy()
        overlay[roi&~decided]=[235,175,45];overlay[exposed]=[65,225,135];overlay[covered]=[220,70,115]
        ear_pics.extend([(Image.fromarray(rgb.astype(np.uint8)),n+" native bald"),(Image.fromarray(rgb8),n+" aligned hairy"),(Image.fromarray(overlay),n+" green skin / pink hair / amber uncertain")])
        for label,mask in (("roi",roi),("exposed",exposed),("covered",covered)):
            Image.fromarray(mask.astype(np.uint8)*255).save(O/("p398_ear_"+n+"_"+label+".png"))
        # Use source-visible ear as negative hair evidence only when the
        # source registration and classifier have enough coverage.
        if reliable:
            hy,hx=np.indices(hd["mask"].shape,dtype=float)
            bx=hx*hd["scale"]+hd["offset"][0];by=hy*hd["scale"]+hd["offset"][1]
            if local_ok:
                bx=cx0+(bx-cx0-dx)/ss;by=cy0+(by-cy0-dy)/ss
            protect=ndi.map_coordinates(exposed.astype(float),[by,bx],order=0,mode="constant",cval=0)>.5
            hd["ear_exposure_mask"]=protect
            hd["clean_mask"]&=~protect;hd["mask"]&=~protect
            # Preserve measured masks separately from the unmodified SAM output.
            for path in ROOT.glob(n+"_*.png"):
                label=path.stem[len(n)+1:]
                if label not in ("ear_cover","crown","braid","sideburn_left","sideburn_right","nape","bun"):continue
                mask=np.asarray(Image.open(path).convert("L"))>127
                corrected=mask&~protect
                Image.fromarray(corrected.astype(np.uint8)*255).save(O/("p398_ear_"+n+"_part_"+label+".png"))
    (O/"p398_ear_source_audit.json").write_text(json.dumps(ear_report,indent=2))
    if ear_pics:montage(ear_pics,"p398_ear_source_review.jpg",cols=3,cell=400)
    def protect_ear_points(xyz):
        p=np.asarray(xyz,float);shape=p.shape[:-1];out=np.zeros(shape,bool)
        for n,ed in ear_data.items():
            if not ed["reliable"]:continue
            ax,dr=axis_for(n);uv=native_project(n,p)
            m=ndi.map_coordinates(ed["exposed"].astype(float),[uv[...,1],uv[...,0]],order=0,mode="constant",cval=0)>.5
            # Only the camera-facing half of the head can hide this ear.
            out|=m&(((p-center)@dr)>.025)
        return out
    def ray(axis,dir,u,z,tree0=scalp):
        p=axis*u+dir*2+np.array([0,0,z]);hit,n,_,_=tree0.ray_cast(Vector(p),Vector(-dir),4)
        return np.array(hit) if hit is not None else None
    def scalp_point(theta,z):
        d=np.array([math.cos(theta),math.sin(theta),0.]);p=np.array([center[0],center[1],z])+d*2
        hit,n,_,_=scalp.ray_cast(Vector(p),Vector(-d),4)
        if hit is not None:return np.array(hit)+d*.004
        # A missing ray never creates a floating point. Use the closest
        # actual cranial slice surface in the intended direction.
        candidates=headV[np.abs(headV[:,2]-z)<.025]
        if len(candidates)<4:candidates=headV[np.argsort(np.abs(headV[:,2]-z))[:24]]
        h=candidates[np.argmax((candidates-center)@d)]
        return h+d*.004
    def clear(P,r):
        # Local clearance at guide samples, not pointwise deformation of a plate.
        P=P.copy()
        for j,p in enumerate(P):
            hit,n,_,_=tree.find_nearest(Vector(p))
            if hit is None:continue
            n=np.array(n);dist=float((p-np.array(hit))@n)
            if dist<r[j]+.001 and dist>-.12:P[j]+=n*(r[j]+.001-dist)
        return P
    def smoothpath(points,steps=38):
        p=np.asarray(points,float);d=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        good=np.r_[True,np.diff(d)>1e-6];p=p[good];d=d[good];assert len(d)>=2
        t=d/d[-1];tt=np.linspace(0,1,steps);return PchipInterpolator(t,p,axis=0)(tt)
    ear_fields={n:(ndi.distance_transform_edt(~ed["exposed"])-ndi.distance_transform_edt(ed["exposed"]),ndi.distance_transform_edt(ed["exposed"],return_indices=True)[1]) for n,ed in ear_data.items() if ed["reliable"] and ed["exposed"].any()}
    ear_gradients={n:np.gradient(sd.astype(float)) for n,(sd,_) in ear_fields.items()}
    def source_constrain_guide(P,rr):
        # Fit the entire swept radius before generating mesh faces.
        # Boundary follows the actual source: visible ear skin only.
        P=P.copy();t=np.linspace(0,1,len(P))
        for _ in range(4):
            for n,(sd,idx) in ear_fields.items():
                ax,dr=axis_for(n);vv=views[n];uv=native_project(n,P)
                gy,gx=ear_gradients[n]
                shift=np.zeros_like(P)
                for j,(u,y) in enumerate(uv):
                    i,k=int(round(y)),int(round(u))
                    if not (1<=i<sd.shape[0]-1 and 1<=k<sd.shape[1]-1):continue
                    if (P[j]-center)@dr<=.025:continue
                    pad=float(rr[j]*vv["h"])+.65
                    if sd[i,k]>=pad:continue
                    near=ray(ax,dr,float(P[j]@ax),float(P[j,2]),tree)
                    if near is not None and float((P[j]-near)@dr)<-.003:continue
                    g=np.array([gx[i,k],gy[i,k]]);length=np.linalg.norm(g)
                    if length<1e-6:
                        g=np.array([idx[1,i,k]-u,idx[0,i,k]-y]);length=np.linalg.norm(g)
                    if length<1e-6:continue
                    g*=min(9.,pad-sd[i,k]+.25)/length
                    shift[j]=(ax*g[0]+np.array([0.,0.,-g[1]]))/vv["h"]
                shift=ndi.gaussian_filter1d(shift,1.8,axis=0)
                shift*=np.clip(t/.08,0,1)[:,None]
                P+=shift
        return P
    def source_safe_radii(P,rr):
        # Narrow a full cross-section smoothly when measured exposed skin
        # constrains its width. Never delete individual mesh faces.
        out=rr.copy()
        for n,(sd,_) in ear_fields.items():
            ax,dr=axis_for(n);vv=views[n];uv=native_project(n,P)
            d=ndi.map_coordinates(sd,[uv[:,1],uv[:,0]],order=1,mode="constant",cval=1000.)
            facing=(P-center)@dr>.025
            for j in np.flatnonzero(facing&(d<rr*vv["h"]+.6)):
                near=ray(ax,dr,float(P[j]@ax),float(P[j,2]),tree)
                if near is not None and float((P[j]-near)@dr)<-.003:continue
                out[j]=min(out[j],max(.0008,(d[j]-.45)/vv["h"]))
        return np.minimum(out,ndi.minimum_filter1d(ndi.gaussian_filter1d(out,1.5),size=3))
    def add(name,guides,mat0=mat,move=False):
        V=[];F=[];UV=[];stats=[];radial=12
        for path,radius in guides:
            P=smoothpath(path);t=np.linspace(0,1,len(P))
            rr=np.maximum(.0008,float(radius)*(.77+.23*np.sin(np.pi*np.clip(t/.92,0,1))**.45)*(1-.91*t**7))
            # Apply bounded, smoothed clearance only after establishing a
            # continuous root-to-tip path. Never snap isolated points outward.
            P=source_constrain_guide(P,rr)
            raw=P.copy();new=clear(P,rr*.55);delta=ndi.gaussian_filter1d(new-raw,1.7,axis=0)
            dn=np.linalg.norm(delta,axis=1);P=raw+delta*np.minimum(1,.025/np.maximum(1e-7,dn))[:,None]
            P=source_constrain_guide(P,rr)
            if name.startswith(("ear_cover_","ear_back_","braid_")):
                root0=P[0].copy()
                for _ in range(4):
                    Q=ndi.gaussian_filter1d(P,1.3,axis=0,mode="nearest")
                    Q[0]=root0
                    P=source_constrain_guide(Q,rr)
                    P[0]=root0
                P=ndi.gaussian_filter1d(P,1.1,axis=0,mode="nearest");P[0]=root0
            rr=source_safe_radii(P,rr)
            seg=np.diff(P,axis=0);unit=seg/np.maximum(1e-9,np.linalg.norm(seg,axis=1))[:,None]
            turns=np.degrees(np.arccos(np.clip(np.sum(unit[1:]*unit[:-1],axis=1),-1,1)))
            bend={"max_turn_degrees":float(turns.max()) if len(turns) else 0.,"sharp_turns_over_80":int((turns[1:-1]>80).sum()),"minimum_radius":float(rr.min())}
            prev=None;off=len(V)
            for i,(p,r) in enumerate(zip(P,rr)):
                tan=P[min(i+1,len(P)-1)]-P[max(i-1,0)];tan/=max(1e-8,np.linalg.norm(tan))
                if prev is None:
                    q=np.array([0.,0.,1.]) if abs(tan[2])<.9 else np.array([1.,0.,0.]);q=q-tan*(q@tan)
                else:q=prev-tan*(prev@tan)
                q/=max(1e-8,np.linalg.norm(q));prev=q;z=np.cross(tan,q)
                for k in range(radial):
                    ang=2*np.pi*k/radial
                    V.append(p+r*(q*np.cos(ang)+z*np.sin(ang)*(.58 if name.startswith(('fringe','sideburn','crown')) else .82)));UV.append((k/radial,t[i]))
                if i:
                    for k in range(radial):
                        l=(k+1)%radial;f=off+(i-1)*radial+k;g=off+(i-1)*radial+l
                        F.append((f,g,g+radial,f+radial))
            F.extend([tuple(off+k for k in range(radial-1,-1,-1)),tuple(off+(len(P)-1)*radial+k for k in range(radial))])
            stats.append({"centerline_length":float(np.linalg.norm(np.diff(P,axis=0),axis=1).sum()),"radius":float(radius),"root":P[0].tolist(),"tip":P[-1].tolist(),**bend})
        assert V and F,name
        ob=mesh("Character_hair_"+name,np.asarray(V),F,mat0)
        bm=bmesh.new();bm.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(ob.data);bm.free()
        for p in ob.data.polygons:p.use_smooth=True
        uv=ob.data.uv_layers.new(name="Longitudinal strand UV")
        for p in ob.data.polygons:
            ids=[ob.data.loops[i].vertex_index for i in p.loop_indices];u=[UV[j][0] for j in ids];seam=max(u)-min(u)>.5
            for i,j in zip(p.loop_indices,ids):
                x,y=UV[j];uv.data[i].uv=(x+1 if seam and x<.5 else x,y)
        parts.append(ob);movable[ob.name]=move
        ob["target_length"]=float(np.ptp(np.array(V)[:,2]))
        records[name]={"method":"cubic spline swept elliptical cross sections","guide_count":len(guides),"guide_measurements":stats,"vertices":len(V),"faces":len(F),"hidden_depth_inferred":True}
        return ob
    # 1. Establish an uninterrupted scalp emission domain on the actual
    # fitted bald head. Hairline is constrained by both the anatomical
    # forehead/temple/ear/nape and the registered full portrait AI masks.
    N=480;R=160;angles=np.linspace(-math.pi/2,3*math.pi/2,N,endpoint=False)
    # Explicit per-view native contour observations and regional measures.
    # Resampling increases evaluation density, not original information.
    source_dims={}
    for n,hd in data.items():
        per={}
        for p in sorted(ROOT.glob(n+"_*.png")):
            name=p.stem[len(n)+1:]
            if name in ("original","ai4x","union"):continue
            m=np.asarray(Image.open(p).convert("L"))>127
            m&=~hd["face_exclusion"]
            if "ear_exposure_mask" in hd:m&=~hd["ear_exposure_mask"]
            if not m.any():continue
            x,y,X,Y=bbox(m);rows=[]
            for row in range(y,Y):
                xs=np.flatnonzero(m[row])
                if len(xs):
                    runs=np.split(xs,np.flatnonzero(np.diff(xs)>1)+1)
                    rows.append([row,[[int(q[0]),int(q[-1])] for q in runs if len(q)>=2]])
            l,top=coord(n,x,y);r,bot=coord(n,X,Y)
            per[name]={"bbox4x":[x,y,X,Y],"world_bounds":[l,r,bot,top],"native_vertical_extent":(Y-y)/4,"scanline_intervals4x":rows}
        source_dims[n]=per
    (O/"p399_feature_measurements.json").write_text(json.dumps(source_dims,indent=1))
    def support(p,normal):
        vals=[]
        for n in data:
            ax,dr=axis_for(n)
            if normal@dr<.48:continue
            d=data[n];v=views[n];u=(v["cx"]+float(p@ax)*v["h"]-d["offset"][0])/d["scale"]
            y=(v["q"]["top"]+(1-p[2])*v["h"]-d["offset"][1])/d["scale"]
            m=d["clean_mask"];i,j=int(round(y)),int(round(u))
            if 0<=i<m.shape[0] and 0<=j<m.shape[1]:vals.append(bool(m[i,j]))
        return float(np.mean(vals)) if vals else 0.
    boundary=[];observed=[]
    for theta in angles:
        d=np.array([math.cos(theta),math.sin(theta),0.]);front=-d[1]
        # Smooth anatomical floor: forehead, over the actual ear, then nape.
        if front>=0:floor=eye+.105+(max(forehead-.025,eye+.15)-eye-.105)*front**.65
        else:floor=eye+.105+(chin+.105-eye-.105)*(-front)**.75
        floor=float(np.clip(floor,chin+.09,ztop-.09))
        # Above ear do not grow hair from the pinna itself. Use bilateral
        # anatomical band and measure front edge against original masks.
        levels=np.linspace(max(chin+.09,floor-.025),min(ztop-.06,floor+.11),120);best=floor;valid=False
        for z in levels:
            p=scalp_point(theta,float(z))
            if support(p+d*.006,d)>=.5 and support(p+d*.006+np.array([0,0,.015]),d)>=.5:
                best=float(z);valid=True;break
        boundary.append(best);observed.append(valid)
    boundary=ndi.gaussian_filter1d(np.asarray(boundary),8,mode="wrap")
    mirror=(-np.arange(N))%N
    # Do not average away measured asymmetric ear coverage.
    boundary=np.asarray(boundary)
    front_crown=np.asarray(Image.open(ROOT/"front_crown.png").convert("L"))>127
    front_crown&=~data["front"]["face_exclusion"]
    front_hd=data["front"];front_view=views["front"]
    # Follow connected crown columns. Hanging fringe is a separate observation.
    # Fit only the anterior azimuths with reliable crown-to-forehead evidence.
    front_observed=[]
    for j,theta in enumerate(angles):
        facing=max(0.,-math.sin(theta))
        if facing<.60:continue
        p=scalp_point(theta,float(boundary[j]));u=float(p[0])
        px=int(round((front_view["cx"]+u*front_view["h"]-front_hd["offset"][0])/front_hd["scale"]))
        if not 2<=px<front_crown.shape[1]-2:continue
        rows=np.flatnonzero(front_crown[:,px-2:px+3].sum(axis=1)>=3)
        if len(rows)<12:continue
        runs=np.split(rows,np.flatnonzero(np.diff(rows)>1)+1);run=max(runs,key=len)
        if len(run)<12:continue
        _,z=coord("front",px,float(run[-1]))
        if not eye+.05<z<ztop-.025:continue
        strength=min(1.,(facing-.60)/.35)*.80
        before=float(boundary[j]);boundary[j]=(1-strength)*before+strength*np.clip(z,before-.075,before+.075)
        front_observed.append({"azimuth":float(theta),"source_x4x":px,"source_edge_y4x":int(run[-1]),"source_z":float(z),"before":before,"after":float(boundary[j])})
    boundary=ndi.gaussian_filter1d(boundary,2,mode="wrap")
    (O/"p398_frontal_growth_audit.json").write_text(json.dumps({"method":"registered crown lower edge separate from fringe","observations":front_observed,"hidden_roots_inferred":True},indent=2))
    # Upper crown height is independently measured from each registered
    # crown mask instead of using the bald apex as finished hair height.
    caps=[source_dims[n]["crown"]["world_bounds"][3] for n in data if "crown" in source_dims[n]]
    crown_height_lift=float(np.clip(np.median(caps)-ztop,.025,.105))
    # Actual ears have a local outward spike. Use smooth scalp radius
    # from adjacent azimuths so the hair cover never becomes a grey ear.
    earz=float(np.mean(lm3[[234,454],2]))
    # Regional nape measurements from profile/back masks; preserve a
    # separate hairline control instead of assigning skin neck to hair.
    nape_values=[source_dims[n]["nape"]["world_bounds"][2] for n in data if "nape" in source_dims[n]]
    if nape_values:
        nape_z=float(np.clip(np.median(nape_values),chin+.055,ztop-.24))
        nape_w=np.maximum(0,np.sin(angles))**2
        boundary=(1-nape_w*.75)*boundary+nape_w*.75*nape_z
    # Techno-cut base: resolve the exposed pinna as a continuous raised
    # boundary of the emission domain BEFORE creating scalp or fringe mesh.
    # No hardcoded open-ear cut for a character whose source covers it.
    original_boundary=boundary.copy();ear_floor=boundary.copy();ear_columns=[]
    for j,theta in enumerate(angles):
        d=np.array([math.cos(theta),math.sin(theta),0.])
        levels=np.linspace(float(boundary[j]),ztop-.035,56)
        pts=np.array([scalp_point(theta,float(z))+d*.012 for z in levels])
        conflict=protect_ear_points(pts)
        if conflict.any():
            z=float(levels[np.flatnonzero(conflict)[-1]])+.014
            ear_floor[j]=min(ztop-.035,max(boundary[j],z));ear_columns.append(j)
    floor=ndi.maximum_filter1d(ear_floor,size=9,mode="wrap")
    boundary=np.maximum(ear_floor,ndi.gaussian_filter1d(floor,2.5,mode="wrap"))
    boundary=np.minimum(boundary,ztop-.035)
    (O/"p398_base_hairline_audit.json").write_text(json.dumps({"stage":"before_fringe","method":"measured forehead, pinna perimeter, nape; continuous raised root boundary","azimuths":N,"ear_constrained_columns":len(ear_columns),"source_supported_fraction":float(np.mean(observed)),"max_boundary_adjustment":float(np.max(abs(boundary-original_boundary))),"hairline_z":boundary.tolist(),"no_post_cut":True},indent=2))
    # The scalp apex is measured, not an open ring. Radial sampling follows
    # the head and yields a thin continuous undercoat rather than tubes
    # spaced apart. Root flow is then grown over this same surface.
    toppts=headV[headV[:,2]>=ztop-.012];apex=toppts.mean(axis=0)
    scalpgrid=np.empty((R,N,3));outer=np.empty_like(scalpgrid);normalgrid=np.empty_like(scalpgrid)
    for j,theta in enumerate(angles):
        d=np.array([math.cos(theta),math.sin(theta),0.])
        for i,t in enumerate(np.linspace(0,1,R)):
            z=ztop-.018-(ztop-.018-boundary[j])*t
            # Start horizontal rays near actual apex, then transition to
            # cranial center. Every surface point is ray cast to the head.
            xy=apex[:2]*(1-t)**3+center[:2]*(1-(1-t)**3)
            p=np.array([xy[0],xy[1],z])+d*2
            hit,nn,_,_=scalp.ray_cast(Vector(p),Vector(-d),4)
            if hit is None:
                q=scalp_point(theta,float(z));nn=d
            else:q=np.array(hit);nn=np.array(nn)
            if nn@d<0:nn=-nn
            scalpgrid[i,j]=q;normalgrid[i,j]=nn/max(1e-8,np.linalg.norm(nn))
            thickness=.003+.017*np.sin(np.pi*(.08+.91*t))**.7
            outer[i,j]=q+normalgrid[i,j]*thickness
    # Smooth the parameterized outer layer, bound displacement and retain
    # a continuous nonpenetrating cover. Thin tapered edge is not a helmet.
    for k in range(3):
        sm=ndi.gaussian_filter(outer[:,:,k],(2.3,3.2),mode=("nearest","wrap"))
        outer[:,:,k]=.40*outer[:,:,k]+.60*sm
        normalgrid[:,:,k]=ndi.gaussian_filter(normalgrid[:,:,k],(2.0,3.0),mode=("nearest","wrap"))
    normalgrid/=np.maximum(1e-8,np.linalg.norm(normalgrid,axis=2))[:,:,None]
    # Smooth local ear impression from the groom surface only, not skin.
    # Keep a continuous cover with natural overhang across upper ears.
    ar=np.arange(N)*2*np.pi/N-math.pi/2
    earband=np.exp(-.5*((scalpgrid[:,:,2]-earz)/.095)**2)*(abs(np.cos(ar))[None,:]**12)
    for k in range(3):
        broad=ndi.gaussian_filter(outer[:,:,k],(4,12),mode=("nearest","wrap"))
        outer[:,:,k]=outer[:,:,k]*(1-.78*earband)+broad*(.78*earband)
    # Bilaterally shared crown envelope, preserving moderate measured
    # asymmetry in the visible source texture rather than shape error.
    mirrored=outer[:,mirror].copy();mirrored[:,:,0]*=-1
    outer=.72*outer+.28*mirrored
    topfade=(1-np.linspace(0,1,R)[:,None])**2
    outer[:,:,2]+=crown_height_lift*topfade
    # Measure source silhouette support at 13 radial depth samples in
    # near-tangent registered views. Do not use frontal face pixels to
    # inflate the entire surface. Missing depth stays explicitly inferred.
    extra=np.zeros((R,N));votes=np.zeros((R,N))
    for n,hd in data.items():
        ax,dr=axis_for(n);vv=views[n];facing=abs(normalgrid@dr)<.38
        for dist in np.linspace(.003,.080,32):
            p=outer+normalgrid*dist
            px=(vv["cx"]+(p@ax)*vv["h"]-hd["offset"][0])/hd["scale"]
            py=(vv["q"]["top"]+(1-p[:,:,2])*vv["h"]-hd["offset"][1])/hd["scale"]
            hit=ndi.map_coordinates(hd["clean_mask"].astype(np.float32),[py,px],order=1,mode="constant",cval=0)>.65
            extra=np.maximum(extra,np.where(hit&facing,dist,0))
        votes+=facing
    extra=ndi.gaussian_filter(extra,(4,6),mode=("nearest","wrap"))
    T=np.linspace(0,1,R)[:,None];U=np.arange(N)[None,:]/N
    # Broad continuous sculpted ridges flow longitudinally. Unlike sparse
    # tubes, ridges belong to the same surface and cannot leave bald gaps.
    phase=2*np.pi*(56*U+.55*np.sin(np.pi*T)*np.sin(2*np.pi*U))
    ridge=(.5+.5*np.cos(phase))**2
    taper=np.sin(np.pi*(.05+.94*T))**.55
    outer+=normalgrid*(np.minimum(extra,.047)*taper+.0045*ridge*taper)[:,:,None]
    # Project the actual reviewed ear-overlap and nape masks into the
    # continuous groom, adding localized cover instead of a global cap.
    regional=np.zeros((R,N))
    for n,hd in data.items():
        ax,dr=axis_for(n);vv=views[n]
        px=(vv["cx"]+(outer@ax)*vv["h"]-hd["offset"][0])/hd["scale"]
        py=(vv["q"]["top"]+(1-outer[:,:,2])*vv["h"]-hd["offset"][1])/hd["scale"]
        for label in ("ear_cover","nape"):
            q=ROOT/(n+"_"+label+".png")
            if not q.is_file():continue
            m=np.asarray(Image.open(q).convert("L"),dtype=np.float32)/255
            val=ndi.map_coordinates(m,[py,px],order=1,mode="constant",cval=0)
            regional=np.maximum(regional,val*np.maximum(0,normalgrid@dr))
    regional=ndi.gaussian_filter(regional,(3,5),mode=("nearest","wrap"))
    outer+=normalgrid*(regional*.012)[:,:,None]
    # Enforce scalp clearance after surface smoothing.
    signed=np.sum((outer-scalpgrid)*normalgrid,axis=2)
    outer+=normalgrid*np.maximum(.003-signed,0)[:,:,None]*(1-.85*earband)[:,:,None]
    # Final continuous emission boundary, BEFORE any mesh is constructed.
    # The earlier anatomical boundary is valid on the scalp, but smoothing,
    # symmetric averaging and radial volume can reintroduce pinna overlap.
    # Reparameterize complete meridians on the final groom, not individual
    # polygons or isolated vertices. All subsequent ribbons and roots use
    # this same corrected domain.
    def ear_clearance_mask(P,margin):
        bad=np.zeros(P.shape[:-1],bool)
        for n,(sd,_) in ear_fields.items():
            ax,dr=axis_for(n);uv=native_project(n,P)
            md=ndi.map_coordinates(sd,[uv[...,1],uv[...,0]],order=1,mode="constant",cval=1000.)
            bad|=(md<margin)&(((P-center)@dr)>.025)
        return bad
    before_vertices=int(ear_clearance_mask(outer,.5).sum())
    initial_outer=outer.copy()
    original_scalpgrid=scalpgrid.copy();original_normals=normalgrid.copy()
    limit=np.ones(N)
    base_trials=[]
    for margin in (.65,1.10,1.55):
        # Look at vertices and both adjacent transverse cell centers.
        mid=(outer+np.roll(outer,-1,axis=1))*.5
        cell=(mid[1:]+mid[:-1])*.5
        bv=ear_clearance_mask(outer,margin)
        bc=ear_clearance_mask(cell,margin)
        bv[:-1]|=bc|np.roll(bc,1,axis=1)
        bv[1:]|=bc|np.roll(bc,1,axis=1)
        if not bv.any():
            base_trials.append({"margin_native_px":margin,"conflict_samples":0,"changed_columns":0})
            break
        proposed=limit.copy()
        for j in range(N):
            rows=np.flatnonzero(bv[:,j])
            if rows.size:
                safe=max(3,int(rows[0])-3)
                proposed[j]=limit[j]*safe/(R-1)
        # Widen the correction locally to avoid a serrated boundary.
        # Keep the upper crown intact and never re-expand a constrained row.
        band=ndi.minimum_filter1d(proposed,size=5,mode="wrap")
        limit=np.minimum(proposed,ndi.gaussian_filter1d(band,2.2,mode="wrap"))
        limit=np.clip(limit,.04,1.)
        rcoords=np.linspace(0,1,R)[:,None]*limit[None,:]*(R-1)
        ccoords=np.broadcast_to(np.arange(N,dtype=float)[None,:],rcoords.shape)
        def resample(field):
            return np.stack([ndi.map_coordinates(field[:,:,k],[rcoords,ccoords],order=1,mode="grid-wrap") for k in range(3)],axis=2)
        outer=resample(initial_outer);scalpgrid=resample(original_scalpgrid)
        normalgrid=resample(original_normals)
        normalgrid/=np.maximum(1e-8,np.linalg.norm(normalgrid,axis=2))[:,:,None]
        base_trials.append({"margin_native_px":margin,"conflict_samples":int(bv.sum()),"changed_columns":int((limit<.9999).sum()),"minimum_remaining_fraction":float(limit.min())})
    after_vertices=int(ear_clearance_mask(outer,.5).sum())
    # Report final measured endpoint height, not the pre-volume approximation.
    boundary=outer[-1,:,2].copy()
    base_audit=json.loads((O/"p398_base_hairline_audit.json").read_text())
    base_audit.update({"final_boundary_method":"pre-mesh complete meridian resampling after volume smoothing","final_boundary_trials":base_trials,"pre_resample_conflict_vertices":before_vertices,"post_resample_conflict_vertices":after_vertices,"final_hairline_z":boundary.tolist()})
    (O/"p398_base_hairline_audit.json").write_text(json.dumps(base_audit,indent=2))
    # Project actual original portrait colors onto the measured surface.
    # Only AI-labeled hair pixels participate. Blend across camera angles,
    # use high-frequency source variation and neutral source palette.
    accum=np.zeros((R,N,3));weight=np.zeros((R,N))
    for n,hd in data.items():
        ax,dr=axis_for(n);vv=views[n]
        px=(vv["cx"]+(outer@ax)*vv["h"]-hd["offset"][0])/hd["scale"]
        py=(vv["q"]["top"]+(1-outer[:,:,2])*vv["h"]-hd["offset"][1])/hd["scale"]
        m=ndi.map_coordinates(hd["clean_mask"].astype(np.float32),[py,px],order=1,mode="constant",cval=0)
        rgb=np.stack([ndi.map_coordinates(hd["rgb"][:,:,k].astype(np.float32),[py,px],order=1,mode="nearest") for k in range(3)],axis=2)
        wt=np.maximum(0,normalgrid@dr)**4*m*(rgb.mean(axis=2)>lo*.8)
        accum+=rgb*wt[:,:,None];weight+=wt
    observed_rgb=np.where(weight[:,:,None]>.01,accum/np.maximum(weight[:,:,None],1e-8),med)
    source_lum=observed_rgb.mean(axis=2);hp=source_lum-ndi.gaussian_filter(source_lum,(2,3),mode=("nearest","wrap"))
    # Preserve bounded original tonal variation rather than a uniform
    # grey sheet. Pixels from explicitly recovered wisps remain available.
    tonal=ndi.gaussian_filter(source_lum,(2,3),mode=("nearest","wrap"))-float(med.mean())
    texsize=2048
    signal=np.asarray(Image.fromarray(hp.astype(np.float32)).resize((texsize,texsize),Image.Resampling.BICUBIC))
    tu=np.arange(texsize,dtype=np.float32)[None,:]/texsize;tv=np.arange(texsize,dtype=np.float32)[:,None]/texsize
    groove=5*np.cos(2*np.pi*(240*tu+.3*np.sin(7*tv)))+2*np.cos(2*np.pi*(487*tu+.1*np.sin(15*tv)))
    height=np.clip(signal,-15,15)*.30+groove
    tone=np.asarray(Image.fromarray(tonal.astype(np.float32)).resize((texsize,texsize),Image.Resampling.BICUBIC))
    shade=np.clip(signal,-18,18)*.55+np.clip(tone,-35,35)*.42+groove*.55
    col=np.uint8(np.clip(med[None,None,:]+shade[:,:,None],0,255))
    # Image pixels are top-down and UV V runs crown-to-nape (top-to-bottom).
    cp=O/"p398_crown_color.png";Image.fromarray(col).save(cp)
    crownmat=material("P398 source mapped continuous groom",tuple((med/255).tolist()))
    node=crownmat.node_tree.nodes.new("ShaderNodeTexImage");node.image=bpy.data.images.load(str(cp.resolve()));node.image.pack()
    crownmat.node_tree.links.new(node.outputs["Color"],crownmat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"])
    crownmat.node_tree.nodes.get("Principled BSDF").inputs["Roughness"].default_value=.50
    attach_normal(crownmat,height,"p398_crown")
    V=outer.reshape(-1,3).tolist();uvs=[(j/N,1-i/(R-1)) for i in range(R) for j in range(N)]
    pole=len(V);V.append((apex+np.array([0,0,crown_height_lift+.008])).tolist());uvs.append((.5,1.))
    F=[]
    for j in range(N):
        k=(j+1)%N;F.append((pole,k,j))
        for i in range(R-1):F.append((i*N+j,i*N+k,(i+1)*N+k,(i+1)*N+j))
    va=np.asarray(V);fc=np.array([va[list(f)].mean(axis=0) for f in F]);base_conflicts=int(protect_ear_points(fc).sum())
    # No cutouts: keep a connected scalp surface, diagnose any residual conflict.
    ob=mesh("Character_hair_growth_surface",np.array(V),F,crownmat)
    bm0=bmesh.new();bm0.from_mesh(ob.data);bmesh.ops.recalc_face_normals(bm0,faces=list(bm0.faces));bm0.to_mesh(ob.data);bm0.free()
    for p in ob.data.polygons:p.use_smooth=True
    uv=ob.data.uv_layers.new(name="Scalp continuous flow")
    for p in ob.data.polygons:
        ids=[ob.data.loops[i].vertex_index for i in p.loop_indices];us=[uvs[k][0] for k in ids if k!=pole];seam=max(us)-min(us)>.5
        for i,k in zip(p.loop_indices,ids):
            u,v=uvs[k]
            if k==pole:u=float(np.mean([x+1 if seam and x<.5 else x for x in us]))
            elif seam and u<.5:u+=1
            uv.data[i].uv=(u,v)
    parts.append(ob);movable[ob.name]=False
    # Export an actual pre-fringe boundary diagnostic and report residuals.
    audit=json.loads((O/"p398_base_hairline_audit.json").read_text());audit["base_surface_ear_conflict_faces"]=base_conflicts;audit["base_surface_faces"]=len(F)
    (O/"p398_base_hairline_audit.json").write_text(json.dumps(audit,indent=2))
    growth_tree=BVHTree.FromPolygons([Vector(p) for p in V],F,all_triangles=False)
    records["growth_surface"]={"method":"continuous measured scalp emission domain","vertices":len(V),"faces":len(F),"hairline_z":boundary.tolist(),"source_supported_fraction":float(np.mean(observed)),"apex_closed":True,"source":"original full portraits","surface_projection_coverage":float(np.mean(weight>.01)),"radial_samples":32,"ridge_count":56,"hidden_boundary_inferred":True}
    # 2. Rounded overlapping hair SURFACES, not circular cords. Their
    # transverse profile blends into the common scalp surface. 48 per
    # side, 80 longitudinal samples, 13 cross-section samples.
    rear_stats=[]
    for side,slots in (("left",[(-1,j) for j in range(28)]),("right",[(1,j) for j in range(28)]),("rear_base",[(s,j) for s in (-1,1) for j in range(28,48)])):
        vs=[];fs=[];uvs2=[];guidestat=[];K=13;L=80
        for sgn,j in slots:
            f=(j+.5)/48;theta=-math.pi/2+sgn*(.035+3.07*f)
            tt=np.linspace(.025,.985,L);q=np.linspace(-1,1,K)
            tgrid,qgrid=np.meshgrid(tt,q,indexing="ij")
            theta_grid=theta+sgn*.17*np.sin(np.pi*tgrid)+qgrid*(.045+.020*np.sin(np.pi*tgrid))
            ri=tgrid*(R-1);ci=((theta_grid+math.pi/2)%(2*np.pi))/(2*np.pi)*N
            p=np.stack([ndi.map_coordinates(outer[:,:,k],[ri,ci],order=1,mode="grid-wrap") for k in range(3)],axis=2)
            nn=np.stack([ndi.map_coordinates(normalgrid[:,:,k],[ri,ci],order=1,mode="grid-wrap") for k in range(3)],axis=2)
            ribbon_lift=(.0004+.0028*(1-qgrid*qgrid)**2)*np.sin(np.pi*tgrid)**.55
            p+=nn*ribbon_lift[:,:,None]
            # Reparameterize the entire ribbon before mesh creation.
            # Scalp smoothing and outward lift can move the distal edge
            # back into the measured pinna opening. Reserve a native-pixel
            # margin and shorten full transverse rows, never cut polygons.
            if side=="rear_base":
                def sample_ribbon(tg):
                    ag=theta+sgn*.17*np.sin(np.pi*tg)+qgrid*(.045+.020*np.sin(np.pi*tg))
                    ri0=tg*(R-1);ci0=((ag+math.pi/2)%(2*np.pi))/(2*np.pi)*N
                    pp=np.stack([ndi.map_coordinates(outer[:,:,k],[ri0,ci0],order=1,mode="grid-wrap") for k in range(3)],axis=2)
                    nn0=np.stack([ndi.map_coordinates(normalgrid[:,:,k],[ri0,ci0],order=1,mode="grid-wrap") for k in range(3)],axis=2)
                    return pp+nn0*((.0004+.0028*(1-qgrid*qgrid)**2)*np.sin(np.pi*tg)**.55)[:,:,None]
                def conflicts(pp):
                    bad=np.zeros(pp.shape[:2],bool)
                    for n,(sd,_) in ear_fields.items():
                        ax,dr=axis_for(n);uv=native_project(n,pp)
                        margin=ndi.map_coordinates(sd,[uv[...,1],uv[...,0]],order=1,mode="constant",cval=1000.)
                        bad|=(margin<1.5)&(((pp-center)@dr)>.025)
                    return bad
                # First collision along root-to-tip growth determines a
                # coherent end boundary shared by the full ribbon width.
                bad=conflicts(p);rows=np.flatnonzero(bad.any(axis=1))
                end=float(tt[-1])
                if len(rows):
                    end=max(.075,float(tt[max(0,int(rows[0])-3)]))
                    tgrid=np.broadcast_to(np.linspace(.025,end,L)[:,None],qgrid.shape).copy()
                    p=sample_ribbon(tgrid)
                # Keep continuity at the scalp but avoid abrupt thickness
                # at the new edge. Residual intrusion is reported.
                rear_stats.append({"slot":int(j),"side":int(sgn),"end_fraction":end,"before_conflict_vertices":int(bad.sum()),"after_conflict_vertices":int(conflicts(p).sum())})
            off=len(vs);vs.extend(p.reshape(-1,3).tolist());uvs2.extend(np.stack(((qgrid+1)/2,1-tgrid),axis=2).reshape(-1,2).tolist())
            for i in range(L-1):
                for k in range(K-1):
                    h=off+i*K+k;fs.append((h,h+1,h+K+1,h+K))
            guide=p[:,K//2];guidestat.append({"root":guide[0].tolist(),"tip":guide[-1].tolist(),"centerline_length":float(np.linalg.norm(np.diff(guide,axis=0),axis=1).sum())})
        partname="rear_base" if side=="rear_base" else "crown_"+side
        # Each crown ribbon follows the already fitted continuous scalp domain.
        # Keep intact ribbon topology; no individual polygon clipping.
        o=mesh("Character_hair_"+partname,np.array(vs),fs,mat)
        bm=bmesh.new();bm.from_mesh(o.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(o.data);bm.free()
        for poly in o.data.polygons:poly.use_smooth=True
        uv=o.data.uv_layers.new(name="Crown lock longitudinal UV")
        for li,loop in enumerate(o.data.loops):uv.data[li].uv=uvs2[loop.vertex_index]
        parts.append(o);movable[o.name]=(side=="rear_base")
        records[partname]={"method":"overlapping curved groom surface ribbons","guide_count":len(slots),"vertices":len(vs),"faces":len(fs),"guide_measurements":guidestat}
    (O/"p398_rear_base_boundary_audit.json").write_text(json.dumps({"method":"whole ribbon root-to-tip reparameterization before meshing","ribbons":rear_stats,"before_conflict_vertices":sum(x["before_conflict_vertices"] for x in rear_stats),"after_conflict_vertices":sum(x["after_conflict_vertices"] for x in rear_stats)},indent=2))
    # 3. Track one connected visible run per row and pin its root onto
    # the scalp. A gap is not crossed by a guide. Front hair depth comes
    # from the growth surface, not a distant fallback plane.
    assert np.ndim(crown_height_lift)==0, "crown height must be scalar before lock measurement"
    def mask_guides(n,label,count,mode):
        m=np.asarray(Image.open(ROOT/(n+"_"+label+".png")).convert("L"))>127
        m&=~data[n]["face_exclusion"]
        axis,d=axis_for(n);isfringe=mode=="fringe";sgn=-1 if label.endswith("left") else 1
        # Reject image pixels outside the anatomical region; allow the
        # measured tip to extend below jaw, but not into armor/crop borders.
        yy,xx=np.indices(m.shape);hd=data[n];vv=views[n]
        U=(xx*hd["scale"]+hd["offset"][0]-vv["cx"])/vv["h"]
        Z=1-(yy*hd["scale"]+hd["offset"][1]-vv["q"]["top"])/vv["h"]
        half=float(np.quantile(abs(headV[:,0]),.985))
        # Reviewed tips are explicitly measured down to the original
        # source cell bottom. No previous arbitrary short cutoff.
        m&=(Z<ztop+crown_height_lift+.035)&(Z>(eye-.29 if isfringe else chin-.60))&(abs(U)<half+.11)
        if isfringe:m&=(sgn*U>-.025)
        else:m&=(sgn*U>half*.52)
        # Search ALL connected components, retaining local overlap between
        # successive native-resolution scanline runs. Dynamic programming
        # avoids committing to a tiny top fragment or jumping across holes.
        labs,_=ndi.label(ndi.binary_closing(m,iterations=2),structure=np.ones((3,3),int))
        counts=np.bincount(labs.ravel());counts[0]=0
        assert counts.max()>30,(label,"no anatomical source component")
        best=None
        for labid in np.argsort(counts)[-12:][::-1]:
            if counts[labid]<30:continue
            cm=labs==labid;x,y,X,Y=bbox(cm)
            tracks=[];prev=[];step=max(1,int(round((Y-y)/220)))
            for row in range(y,Y,step):
                ix=np.flatnonzero(cm[row])
                runs=[a for a in np.split(ix,np.flatnonzero(np.diff(ix)>1)+1) if len(a)>=2]
                curr=[]
                for run in runs:
                    # Match overlapping intervals; adjacent boundaries may
                    # move by a few pixels, but no distant bridge is allowed.
                    candidates=[]
                    for score,seq in prev:
                        py,pr=seq[-1];gap=row-py
                        distance=max(0,int(run[0])-int(pr[-1]),int(pr[0])-int(run[-1]))
                        if gap<=step*3 and distance<=max(3,step*2):
                            dc=abs(float(run.mean())-float(pr.mean()))
                            if dc<=max(8,2.5*step+.45*(len(pr)+len(run))):
                                candidates.append((score+step+.025*len(run)-.12*dc,seq+[(row,run)]))
                    node=max(candidates,key=lambda q:q[0]) if candidates else (step+.025*len(run),[(row,run)])
                    curr.append(node);tracks.append(node)
                prev=curr+[p for p in prev if row-p[1][-1][0]<step*3]
            for score,seq in tracks:
                if len(seq)<4:continue
                span=seq[-1][0]-seq[0][0]
                val=score+.4*span
                if best is None or val>best[0]:best=(val,seq,int(labid))
        assert best is not None,(n,label,"no connected anatomical scanline path")
        _,rows,selected=best
        # Resample the validated track, not the entire component bbox.
        # Keep actual endpoint locations, without inventing missing length.
        ids=np.unique(np.round(np.linspace(0,len(rows)-1,min(120,len(rows)))).astype(int))
        rows=[rows[i] for i in ids]
        print("P397 connected guide",n,label,"rows",len(rows),"span",rows[-1][0]-rows[0][0],flush=True)
        # Select a root on the actual growth surface near the first
        # visible sample. Follow the scalp for attached hair; free tips
        # retain depth and smooth gravity direction.
        guides=[];widths=np.array([max(1,np.ptp(ix))*hd["scale"]/vv["h"] for _,ix in rows])
        for j in range(count):
            f=(j+.5)/count;p2=np.array([coord(n,float(np.quantile(ix,f)),row) for row,ix in rows])
            p2=ndi.gaussian_filter1d(p2,1.8,axis=0);r=float(np.clip(np.quantile(widths,.70)/(count*.98),.005,.024))
            p2[:,0]=np.clip(p2[:,0],-half-.075,half+.075)
            # Nearest surface sample in projection, in the correct side.
            flat=outer.reshape(-1,3);pr=flat@axis
            score=((pr-p2[0,0])/.06)**2+((flat[:,2]-p2[0,1])/.09)**2
            score+=np.where((flat-center)@d>0,0,50)
            root=flat[np.argmin(score)].copy()
            dep=float(root@d)+.004;path=[root]
            # Measure the anterior hanging lock in both profile images
            # at corresponding heights. Exclude central facial pixels;
            # average depth where source evidence exists.
            depthprofiles=[]
            for sn in ("left90","right90"):
                sd=data[sn];sv=views[sn]
                label2="sideburn_left" if sn=="left90" else "sideburn_right"
                sm=np.asarray(Image.open(ROOT/(sn+"_"+label2+".png")).convert("L"))>127
                sm&=~sd["face_exclusion"]
                zzs=[];ds=[]
                for row in np.flatnonzero(sm.any(axis=1)):
                    xs=np.flatnonzero(sm[row]);xx=float(np.median(xs))
                    sy,sz=coord(sn,xx,row)
                    zzs.append(sz);ds.append(-sy if sn=="left90" else sy)
                if len(zzs)>10:
                    ii=np.argsort(zzs);depthprofiles.append((np.array(zzs)[ii],ndi.gaussian_filter1d(np.array(ds)[ii],4)))
            for i,(u,z) in enumerate(p2):
                q=i/max(1,len(p2)-1)
                hit=ray(axis,d,float(u),float(z),tree)
                if hit is not None:
                    target=float(hit@d)+r*.65+.005
                    # A smoothed bounded depth field prevents jumping
                    # between face, ear and background surface hits.
                    dep+=float(np.clip(target-dep,-.005,.007))*(.65 if q>.3 else .9)
                if not isfringe and q>.25:
                    ds=[float(np.interp(z,zs,ds0)) for zs,ds0 in depthprofiles if zs[0]<=z<=zs[-1]]
                    if ds:
                        want=float(np.median(ds));dep+=float(np.clip(want-dep,-.004,.004))*.5
                pt=axis*u+d*dep+np.array([0,0,z])
                # Blend near root; free tips never start off scalp.
                w=min(1,(i+1)/7);pt=root*(1-w)+pt*w
                path.append(pt)
            path=np.asarray(path);path=ndi.gaussian_filter1d(path,1.3,axis=0);path[0]=root
            guides.append((path,r))
        return guides
    def paired(prefix,count,mode):
        left=mask_guides("front",prefix+"_left",count,mode)
        right=mask_guides("front",prefix+"_right",count,mode)
        # Preserve each independently measured source tip. No bilateral
        # equalization or imposed extra length on asymmetric characters.
        a=np.array([float(p[-1,2]) for p,r in left]);b=np.array([float(p[-1,2]) for p,r in right])
        target=float(np.median(np.r_[a,b]));out=[left,right]
        if prefix=="fringe":
            middle=[]
            for i in range(2):
                # Central strands retain the observed full path; assign
                # ownership based on the root/upper projection, not a fixed
                # shortening ratio. All three parts remain independent.
                ids=sorted(range(len(out[i])),key=lambda j:abs(float(np.median(out[i][j][0][:max(3,len(out[i][j][0])//2),0]))))[:3]
                middle.extend(out[i][j] for j in ids)
                out[i]=[q for j,q in enumerate(out[i]) if j not in ids]
            # Derive color support from the observed fringe masks, using
            # the actual six central guide projections instead of inventing
            # an independent input mask. Preserve all three geometry parts.
            assert middle and all(out),"central fringe guide partition incomplete"
            front=data["front"];vv=views["front"]
            observed=np.zeros(front["clean_mask"].shape,bool)
            for side in ("left","right"):
                observed|=np.asarray(Image.open(ROOT/("front_fringe_"+side+".png")).convert("L"))>127
            support=Image.new("L",(observed.shape[1],observed.shape[0]))
            draw=ImageDraw.Draw(support)
            for path,radius in middle:
                p=np.asarray(path,float)
                x=(vv["cx"]+p[:,0]*vv["h"]-front["offset"][0])/front["scale"]
                y=(vv["q"]["top"]+(1-p[:,2])*vv["h"]-front["offset"][1])/front["scale"]
                width=max(2,int(round(2*radius*vv["h"]/front["scale"])))
                draw.line(list(zip(x.tolist(),y.tolist())),fill=255,width=width)
            central=observed&(np.asarray(support)>0)&~front["face_exclusion"]
            if central.sum()<20:
                # Color-only fallback; the geometry remains measured.
                central=observed&~front["face_exclusion"]
            Image.fromarray(central.astype(np.uint8)*255).save(O/"p398_fringe_center_source.png")
            add("fringe_center",middle,mat0=lock_material("fringe_center",central),move=False)
            records["fringe_center"]["source_mask"]="derived from observed bilateral fringe and central guide projections"
            records["fringe_center"]["source_pixels"]=int(central.sum())
            records["fringe_center"]["independent_input_required"]=False
        add(prefix+"_left",out[0],mat0=lock_material(prefix+"_left"),move=mode!="fringe");add(prefix+"_right",out[1],mat0=lock_material(prefix+"_right"),move=mode!="fringe")
        records[prefix+"_left"]["paired_source_tip_z"]=target
        records[prefix+"_right"]["paired_source_tip_z"]=target
        records[prefix+"_left"]["original_tip_z"]=a.tolist();records[prefix+"_right"]["original_tip_z"]=b.tolist()
    paired("fringe",20,"fringe")
    paired("sideburn",24,"loose")
    # Regional source masks are measured independently; profile defines the
    # ear cover, back defines falling locks and nape. Hidden depth is inferred.
    def regional_guides(n,label,count,side=0,fall=0.):
        mask=np.asarray(Image.open(ROOT/(n+"_"+label+".png")).convert("L"))>127
        hd=data[n];axis,d=axis_for(n)
        if "ear_exposure_mask" in hd:mask&=~hd["ear_exposure_mask"]
        yy,xx=np.where(mask)
        assert len(xx)>30,(n,label,"regional source missing")
        low,high=np.quantile(yy,[.04,.96]);rows=np.unique(np.round(np.linspace(low,high,48)).astype(int))
        rows=[(int(y),np.flatnonzero(mask[y])) for y in rows if mask[y].sum()>=2]
        if label=="ear_cover":
            # Follow one connected source interval per row. Do not hop
            # from the front to the back of an exposed ear across a gap.
            runs=[(y,[q for q in np.split(xs,np.flatnonzero(np.diff(xs)>1)+1) if len(q)>=2]) for y,xs in rows]
            states=[];best=None
            for y,rr0 in runs:
                current=[]
                for run in rr0:
                    candidates=[]
                    for cost,seq in states:
                        yp,rp=seq[-1]
                        gap=max(0,int(run[0])-int(rp[-1]),int(rp[0])-int(run[-1]))
                        if 0<y-yp<=max(12,mask.shape[0]//12) and gap<=max(4,(y-yp)*2):
                            candidates.append((cost+1+.003*len(run)-.03*gap,seq+[(y,run)]))
                    candidate=max(candidates,key=lambda x:x[0]) if candidates else (1.+.003*len(run),[(y,run)])
                    current.append(candidate)
                    if best is None or candidate[0]>best[0]:best=candidate
                states=current
            if best is not None and len(best[1])>=6:rows=best[1]
        assert len(rows)>=6,(n,label,"regional mask too short")
        flat=outer.reshape(-1,3);proj=flat@axis;front=(flat-center)@d
        result=[]
        for j in range(count):
            frac=(j+.5)/count
            uv=np.array([coord(n,float(xs[min(len(xs)-1,int(frac*len(xs)))]),y) for y,xs in rows])
            uv=ndi.gaussian_filter1d(uv,1.5,axis=0)
            cost=((proj-uv[0,0])/.045)**2+((flat[:,2]-uv[0,1])/.055)**2+np.where(front>0,0,100)
            if side:cost+=np.where(side*flat[:,0]>.09,0,10000)
            root=flat[int(np.argmin(cost))].copy();dep=float(root@d)
            if label=="ear_cover":
                assert side*d[0]>.9,(n,side,"profile direction mismatch")
            widths=[np.ptp(xs)*hd["scale"]/views[n]["h"] for _,xs in rows]
            radius=float(np.clip(np.quantile(widths,.55)/(count*1.4),.003,.014))
            path=[root]
            for k,(u,z) in enumerate(uv):
                t=(k+1)/len(uv)
                hit=ray(axis,d,float(u),float(z),tree)
                if hit is not None:
                    want=float(hit@d)+radius+.012
                    if label=="ear_cover":dep=max(want,dep-.008)
                    elif label.startswith("sideburn") and n=="back":
                        # Set posterior free-lock depth from the observed head
                        # surface and allow a finite swept clearance envelope.
                        want+=.016*min(1,t*3)
                        dep=max(want,dep-.006)
                    else:dep+=float(np.clip(want-dep,-.008,.012))*.8
                p=axis*u+d*dep+np.array([0,0,z-fall*t*t])
                if side and n=="back":p[0]=side*max(.065,abs(p[0]))
                if label=="ear_cover":p[0]=side*max(.11,side*p[0])
                p=root*(1-min(1,t*8))+p*min(1,t*8)
                path.append(p)
            p=ndi.gaussian_filter1d(np.asarray(path),1.1,axis=0);p[0]=root
            if label.startswith("sideburn") and n=="back":
                # Correct free-hanging posterior paths before sweeping their
                # cross-sections; retain the scalp-connected root.
                t=np.linspace(0,1,len(p));margin=(np.sin(np.pi*np.minimum(1,t*2)/2)**2)*.012
                for k in range(1,len(p)):
                    hit=ray(axis,d,float(p[k]@axis),float(p[k,2]),tree)
                    if hit is not None:
                        p[k]+=d*max(0.,float(hit@d)+radius+margin[k]-float(p[k]@d))
                p=ndi.gaussian_filter1d(p,.65,axis=0);p[0]=root
            result.append((p,radius))
        return result,{"source_view":n,"source_mask":label,"pixel_area":int(mask.sum()),"pixel_bounds":list(map(int,bbox(mask))),"observed_rows":len(rows),"depth_inferred":True}
    for side,sgn,n in (("left",-1,"right90"),("right",1,"left90")):
        for name,view,label,count,fall in (("ear_cover_"+side,n,"ear_cover",7,0.),("ear_back_"+side,"back","sideburn_"+("right" if side=="left" else "left"),18,.015)):
            guides,measurement=regional_guides(view,label,count,sgn,fall)
            add(name,guides,move=name.startswith("ear_back"));records[name]["independent_source_measurement"]=measurement
    guides,measurement=regional_guides("back","nape",32,0,.008)
    add("nape",guides,move=True);records["nape"]["independent_source_measurement"]=measurement

    # Side/back source sets bun extent; interleaved three-strand braids
    # follow true 3D helical crossovers along the curved scalp.
    bm=np.asarray(Image.open(ROOT/"back_bun.png").convert("L"))>127;x,y,X,Y=bbox(bm)
    l,zt=coord("back",x,y);r,zb=coord("back",X,Y);bc=np.array([-(l+r)/2,center[1],(zt+zb)/2])
    hit=ray(np.array([1.,0,0]),np.array([0,1.,0]),bc[0],bc[2],scalp)
    bc[0]*=.15
    bc[1]=(float(hit[1]) if hit is not None else float(center[1])+.14)+.033
    bw=float(np.clip(abs(r-l)*.63,.055,.19));bh=float(np.clip(abs(zt-zb)*.63,.055,.15))
    # Profile bun masks constrain posterior extension, not just back-view width.
    deps=[]
    for sn,sign in (("left90",1),("right90",-1)):
        if "bun" in source_dims[sn]:
            l0,r0,b0,t0=source_dims[sn]["bun"]["world_bounds"]
            deps.append(max(sign*l0,sign*r0))
    if deps:bc[1]=max(bc[1],min(float(np.median(deps))-.035,bc[1]+.06))
    for side,sgn in (("left",-1),("right",1)):
        # Determine observed side braid vertical endpoints; use true
        # 3D centerline on scalp, not an image-plane emboss.
        n="right90" if sgn<0 else "left90";m=np.asarray(Image.open(ROOT/(n+"_braid.png")).convert("L"))>127
        if "ear_exposure_mask" in data[n]:m&=~data[n]["ear_exposure_mask"]
        x,y,X,Y=bbox(m);_,bt=coord(n,x,y);_,bb=coord(n,X,Y)
        zhi=float(np.clip(bt,ztop-.23,ztop-.05));zlo=float(np.clip(bb,chin+.14,zhi-.02))
        paths=[]
        for k in range(3):
            path=[]
            for j,t in enumerate(np.linspace(0,1,40)):
                theta=-math.pi/2+sgn*(.70+2.35*t)
                p=scalp_point(theta,zhi+(zlo-zhi)*t);q=2*math.pi*(5.0*t+k/3)
                dr=np.array([math.cos(theta),math.sin(theta),0.])
                # Place braid on the OUTER hair surface, not beneath it.
                col=int(round(((theta+math.pi/2)%(2*math.pi))/(2*math.pi)*N))%N
                row=int(np.argmin(abs(outer[:,col,2]-p[2])));p=outer[row,col].copy()
                p=p+dr*(.022+.017*math.cos(q))+np.array([0,0,.024*math.sin(q)])
                p=p*(1-t**5)+(bc+np.array([sgn*bw*.5,0,0]))*t**5;path.append(p)
            paths.append((path,.022))
        add("braid_"+side,paths)
    # Closed gathered bun volume, attached to posterior scalp. Spiral
    # ridges are sculpted on its surface rather than creating a torus hole.
    verts=[];faces=[];uvbun=[];M=96;J=48;depth=float(np.clip(bw*.55,.027,.065))
    for i in range(1,J):
        phi=np.pi*i/J
        for j in range(M):
            th=2*np.pi*j/M
            relief=1+.045*np.cos(10*th+5*phi)*np.sin(phi)
            verts.append(bc+np.array([bw*np.sin(phi)*np.cos(th),depth*np.cos(phi),bh*np.sin(phi)*np.sin(th)])*relief)
            uvbun.append((j/M,i/J))
    frontpole=len(verts);verts.append(bc+np.array([0,depth,0]));uvbun.append((.5,0))
    backpole=len(verts);verts.append(bc-np.array([0,depth,0]));uvbun.append((.5,1))
    for j in range(M):
        k=(j+1)%M;faces.append((frontpole,j,k))
        for i in range(J-2):faces.append((i*M+j,(i+1)*M+j,(i+1)*M+k,i*M+k))
        faces.append((backpole,(J-2)*M+k,(J-2)*M+j))
    bun=mesh("Character_hair_rear_hair_bun",np.array(verts),faces,crownmat)
    bm=bmesh.new();bm.from_mesh(bun.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(bun.data);bm.free()
    uv=bun.data.uv_layers.new(name="Gathered spiral UV")
    for li,loop in enumerate(bun.data.loops):uv.data[li].uv=uvbun[loop.vertex_index]
    parts.append(bun);movable[bun.name]=False
    records["rear_hair_bun"]={"method":"closed sculpted spiral volume","vertices":len(verts),"faces":len(faces),"observed_width":2*bw,"observed_height":2*bh,"depth_inferred":depth,"center":bc.tolist()}
    # Ribbon from blue pixels in original back portrait. Bow loops and two
    # tapered tails are independent geometry, with no extra image.
    ribbon=material("P397 original navy ribbon",(.035,.055,.12))
    rm=np.asarray(Image.open(ROOT/"back_ribbon.png").convert("L"))>127
    x,y,X,Y=bbox(rm);l,zt=coord("back",x,y);r,zb=coord("back",X,Y)
    rc=np.array([-(l+r)/2,bc[1]+.048,zt]);rw=float(np.clip(abs(r-l)/2,.025,.09))
    guides=[]
    for s in (-1,1):
        guides.append(([rc,rc+np.array([s*rw,.008,-.012]),rc+np.array([s*rw,.015,-.04]),rc+np.array([0,.008,-.025])],.012))
        guides.append(([rc,rc+np.array([s*rw*.55,.012,-.05]),np.array([rc[0]+s*rw*.7,rc[1]+.01,zb])],.009))
    add("ribbon",guides,ribbon,True)
    # Keep actual measured source masks and inferred guide geometry separate.
    # Geometry diagnostics: root separation measured against the
    # continuous growth surface, including previously floating fringe.
    rootgaps={}
    for name,rec in records.items():
        if not name.startswith(("fringe","sideburn","crown","ear_cover","ear_back","nape","rear_base")):continue
        ds=[]
        for g in rec["guide_measurements"]:
            hit,_,_,dist=growth_tree.find_nearest(Vector(g["root"]))
            if hit is not None:ds.append(float(dist))
        rootgaps[name]={"max_gap":max(ds) if ds else None,"mean_gap":float(np.mean(ds)) if ds else None}
    (O/"p394_scalp_surface.json").write_text(json.dumps({"method":"continuous ray sampled scalp domain before bundles","root_guide_groups":6,"head_top":ztop,"no_independent_hair_source":True,"hairline_z":boundary.tolist(),"azimuth_samples":N,"vertical_samples":R,"hairline_samples_per_azimuth":120,"radial_depth_trials":32,"crown_lift_from_source":crown_height_lift,"surface_projection_coverage":float(np.mean(weight>.01)),"source_supported_fraction":float(np.mean(observed)),"apex_closed":True,"root_gaps":rootgaps},indent=2))
    (O/"p394_surface_parts.json").write_text(json.dumps(records,indent=2))
    records["ear_source_measurements"]=ear_report
    return parts,movable,records
def fit_face(head,neck,target,seam,O):
    # Actual geometry repair, not just texture shading. Smooth high
    # frequency bumps while anchoring detected feature curves and the rim.
    V=np.array([tuple(head.matrix_world@v.co) for v in head.data.vertices]);F=[tuple(p.vertices) for p in head.data.polygons]
    tree=BVHTree.FromPolygons([Vector(x) for x in V],F,all_triangles=False)
    groups={"eyes":[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246,263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466],"nose":[1,2,4,5,6,19,94,97,98,327,326,168,195,197],"lips":[61,185,40,39,37,0,267,269,270,409,291,308,415,310,311,312,13,14,78,17,84,91],"jaw":[152,172,136,150,149,176,148,377,400,378,379,365,397]}
    pts={};allp=[]
    for n,ids in groups.items():
        hits=[]
        for i in ids:
            x,z=target[i];p,_,_,_=tree.ray_cast(Vector((float(x),-3,float(z))),Vector((0,1,0)),6)
            if p is not None:hits.append(tuple(p))
        assert hits,n;pts[n]=np.asarray(hits);allp.extend(hits)
    aa=[];bb=[]
    for f in F:
        for i,j in enumerate(f):k=f[(i+1)%len(f)];aa.extend([j,k]);bb.extend([k,j])
    a=np.array(aa);b=np.array(bb);degree=np.maximum(1,np.bincount(a,minlength=len(V)))[:,None]
    def avg(x):
        mean=np.zeros_like(x);np.add.at(mean,a,x[b]);return mean/degree
    d=cKDTree(allp).query(V)[0]
    # Keep anatomical feature curves and seam fixed; allow surrounding
    # cheek/jaw/forehead/temple/neck transition to relax without shrink.
    protect=np.exp(-.5*(d/.008)**2);w=(1-protect)*np.clip((V[:,2]-seam)/.045,0,1)
    w*=np.where(V[:,1]<.12,1.,.65)
    initial=np.linalg.norm(V-avg(V),axis=1);out=V.copy()
    for _ in range(14):
        for lam in (.42,-.43):
            diff=avg(out)-out;mag=np.linalg.norm(diff,axis=1);diff*=np.minimum(1,.0015/np.maximum(mag,1e-9))[:,None]
            out+=lam*w[:,None]*diff
        shift=out-V;length=np.linalg.norm(shift,axis=1);out=V+shift*np.minimum(1,.006/np.maximum(length,1e-9))[:,None]
    final=np.linalg.norm(out-avg(out),axis=1)
    region=w>.6;accepted=bool(region.any() and np.median(final[region])<=np.median(initial[region]))
    if not accepted:out=V.copy()
    # Fit the lower frontal outline to the native jaw landmark curve.
    # Narrow only where the source is narrower; preserve chin height,
    # mouth and seam. Never impose a universal V-shaped jaw.
    jc=target[152];jawids=([148,176,149,150,136,172],[377,400,378,379,365,397])
    jaw_before=[];jaw_after=[];baseout=out.copy()
    for ids in jawids:
        raw=target[[152]+list(ids)];side=1 if np.median(raw[1:,0])>jc[0] else -1
        order=np.argsort(raw[:,1]);z0=raw[order,1];width=np.abs(raw[order,0]-jc[0])
        zlo=float(jc[1]+.018);zhi=float(min(z0.max()-.008,jc[1]+.16))
        if zhi<=zlo:continue
        zs=np.linspace(zlo,zhi,97);want=np.interp(zs,z0,width)
        def widths(arr):
            ret=[]
            for z in zs:
                sel=(abs(arr[:,2]-z)<.012)&(arr[:,1]<.015)&(side*(arr[:,0]-jc[0])>0)
                ret.append(float(np.quantile(side*(arr[sel,0]-jc[0]),.98)) if sel.sum()>3 else np.nan)
            ret=np.array(ret);valid=np.isfinite(ret)
            if valid.sum()<5:return None
            return np.interp(zs,zs[valid],ret[valid])
        got=widths(out)
        if got is None:continue
        dz=out[:,2];dx=side*(out[:,0]-jc[0])
        ratio=np.clip(want/np.maximum(got,.015),.85,1.03)
        band=np.clip((dz-jc[1])/.025,0,1)*np.clip((zhi+.025-dz)/.045,0,1)*np.clip((dz-seam)/.045,0,1)
        lateral=np.clip((dx-.025)/.045,0,1);anterior=np.clip((.055-out[:,1])/.065,0,1)
        cand=out.copy();cand[:,0]=out[:,0]+side*dx*(np.interp(dz,zs,ratio)-1)*band*lateral*anterior
        g1=widths(cand);e0=float(np.mean(abs(got-want)));e1=float(np.mean(abs(g1-want))) if g1 is not None else e0+1
        jaw_before.append(e0);jaw_after.append(min(e0,e1))
        if e1<e0:out=cand
    # Remove high-frequency chin-underjaw and neck folds while anchoring
    # the lip landmarks, head/neck shared rim and planar bottom.
    chinzone=np.exp(-.5*((out[:,2]-jc[1]+.018)/.052)**2)*np.clip((out[:,2]-seam)/.04,0,1)
    chinzone*=1-np.exp(-.5*(d/.010)**2)
    for _ in range(8):
        for lam in (.42,-.43):
            diff=avg(out)-out;mag=np.linalg.norm(diff,axis=1)
            out+=lam*chinzone[:,None]*diff*np.minimum(1,.002/np.maximum(mag,1e-9))[:,None]
    nv=np.array([tuple(neck.matrix_world@v.co) for v in neck.data.vertices]);ne=set()
    for p in neck.data.polygons:
        f=list(p.vertices)
        for a0,b0 in zip(f,f[1:]+f[:1]):ne.add((a0,b0));ne.add((b0,a0))
    ni,nj=np.array(sorted(ne)).T;nd=np.maximum(1,np.bincount(ni,minlength=len(nv)))[:,None]
    nw=np.clip((seam-nv[:,2])/.035,0,1)*np.clip(nv[:,2]/.025,0,1);nn=nv.copy()
    for _ in range(12):
        for lam in (.45,-.46):
            av=np.zeros_like(nn);np.add.at(av,ni,nn[nj]);df=av/nd-nn;mag=np.linalg.norm(df,axis=1)
            nn+=lam*nw[:,None]*df*np.minimum(1,.002/np.maximum(mag,1e-9))[:,None]
    # The existing cap is not reconstructed here; hold the cut plane.
    nn[nv[:,2]<.002,2]=nv[nv[:,2]<.002,2]
    invn=neck.matrix_world.inverted()
    for v,p in zip(neck.data.vertices,nn):v.co=invn@Vector(p)
    neck.data.update()
    final=np.linalg.norm(out-avg(out),axis=1)
    inv=head.matrix_world.inverted()
    for v,q in zip(head.data.vertices,out):v.co=inv@Vector(q)
    head.data.update()
    rec={"method":"feature anchored nonshrinking Taubin mesh smoothing","accepted":accepted,"vertices":len(V),"before_median_laplacian":float(np.median(initial[region])) if region.any() else None,"after_median_laplacian":float(np.median(final[region])) if region.any() else None,"max_displacement":float(np.max(np.linalg.norm(out-V,axis=1))),"feature_hits":{k:len(p) for k,p in pts.items()},"visual_verified":False,"jaw_native_curve_error_before":jaw_before,"jaw_native_curve_error_after":jaw_after,"neck_smoothed_vertices":int((nw>0).sum()),"neck_shared_rim_fixed":True}
    (O/"p393_mesh_correction.json").write_text(json.dumps(rec,indent=2));return rec
def regression(parts,hairdata,views,scene,render,material,montage,O):
    # Actual multi-view Blender renders, image-overlap residuals, geometry
    # correction trials and rollback. No acceptance from a proxy alone.
    prev={o:o.hide_render for o in scene.objects if o.type=="MESH"};mats={o:list(o.data.materials) for o in prev}
    world=tuple(scene.world.color);white=material("P393 mask white",(1,1,1));black=material("P393 mask black",(0,0,0))
    items=[];scores={};expected={};affines={};original={}
    for hd in hairdata:
        n=hd["name"];v=views[n];k=1.24*v["h"]/512;sc=hd["scale"];off=hd["offset"]
        af=(k/sc,0,(v["cx"]-k*256-off[0])/sc,0,k/sc,(v["q"]["top"]+v["h"]/2-k*256-off[1])/sc)
        affines[n]=af
        expected[n]=np.asarray(Image.fromarray(hd["clean_mask"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,af,Image.Resampling.NEAREST))>127
    def measure(tag):
        masks={};scs={}
        for hd in hairdata:
            n=hd["name"]
            got=np.asarray(render("p393_hair_mask_"+tag+"_"+n+".png",hd["angle"],kind="MATERIAL",flat=True).convert("RGB")).max(axis=2)>127
            masks[n]=got;ref=expected[n];scs[n]=float((got&ref).sum()/max(1,(got|ref).sum()))
        return masks,scs
    def diagnostic(mask,ref):
        rgb=np.zeros((512,512,3),np.uint8);rgb[mask&ref]=[70,220,145];rgb[ref&~mask]=[255,70,70];rgb[mask&~ref]=[70,155,255]
        return Image.fromarray(rgb)
    movable=[o for o in parts if any(k in o.name for k in ("fringe","sideburn","side_lock","rear_hair"))]
    skin=bpy.data.objects.get("Character_skin_continuous")
    assert skin is not None
    tree=BVHTree.FromPolygons([skin.matrix_world@v.co for v in skin.data.vertices],[tuple(p.vertices) for p in skin.data.polygons],all_triangles=False)
    def penetrations(o,arr):
        count=0
        for p in arr[::max(1,len(arr)//1500)]:
            hit,n,_,_=tree.find_nearest(Vector(p))
            if hit is not None and (Vector(p)-hit).dot(n)<-.001:count+=1
        return count
    def setv(o,V):
        for v,p in zip(o.data.vertices,V):v.co=Vector(p)
        o.data.update()
    trials=[]
    try:
        # Match the VISIBLE hair of the source; actual skin/ears occlude
        # far-side locks. Previously every hidden surface was counted.
        for o in prev:
            o.hide_render=prev[o] if o not in parts else False
            for i in range(len(o.data.materials)):
                o.data.materials[i]=white if o in parts and not o.name.endswith("_ribbon") else black
        scene.world.color=(0,0,0)
        masks,scores=measure("before");initial=dict(scores);initial_masks=dict(masks)
        source_fields={n:np.gradient(ndi.gaussian_filter(ndi.distance_transform_edt(~ref)-ndi.distance_transform_edt(ref),1.1)) for n,ref in expected.items()}
        source_distances={n:ndi.distance_transform_edt(~ref)-ndi.distance_transform_edt(ref) for n,ref in expected.items()}
        for attempt in range(4):
            edge_fields={n:ndi.distance_transform_edt(got)-ndi.distance_transform_edt(~got) for n,got in masks.items()}
            backup={o:np.array([tuple(v.co) for v in o.data.vertices]) for o in movable}
            changed=0
            for o,V in backup.items():
                delta=np.zeros_like(V);weights=np.zeros(len(V))
                for hd in hairdata:
                    n=hd["name"];ref=expected[n];got=masks[n]
                    if not ref.any() or not got.any():continue
                    a=math.radians(hd["angle"]);axis=np.array([math.cos(a),math.sin(a),0.])
                    px=256+(V@axis)*512/1.24;py=256+(.5-V[:,2])*512/1.24
                    # Signed distance to source boundary; only move visible
                    # silhouette-near excess vertices, never internal roots.
                    sd=source_distances[n]
                    gy,gx=source_fields[n];coords=[py,px]
                    err=ndi.map_coordinates(sd,coords,order=1,mode="nearest")
                    edge=edge_fields[n]
                    on=abs(ndi.map_coordinates(edge,coords,order=1,mode="nearest"))<3.5
                    w=on&(abs(err)>1.2)&(abs(err)<36)&(px>=1)&(px<511)&(py>=1)&(py<511)
                    dx=ndi.map_coordinates(gx,coords,order=1,mode="nearest");dy=ndi.map_coordinates(gy,coords,order=1,mode="nearest")
                    step=np.clip(err,-3.,4.)*512**-1*1.24*.55
                    delta+=(-dx[:,None]*axis+dy[:,None]*np.array([0,0,1.]))*(step*w)[:,None];weights+=w
                z=V[:,2];root=np.clip((z.max()-z)/max(.001,np.ptp(z))/.25,0,1)
                root=np.clip((root-.35)/.65,0,1)
                move=delta/np.maximum(1,weights)[:,None]*root[:,None]
                # Smooth the correction field itself so render feedback
                # cannot create new serrated silhouettes.
                ee=np.array([tuple(e.vertices) for e in o.data.edges],dtype=int)
                ii,jj=np.concatenate((ee,ee[:,::-1]),axis=0).T
                deg=np.maximum(1,np.bincount(ii,minlength=len(V)))[:,None]
                for _ in range(5):
                    av=np.zeros_like(move);np.add.at(av,ii,move[jj])
                    move=.35*move+.65*av/deg
                move*=root[:,None]
                cand=V+move
                if o.get("target_length") and attempt==1:
                    # Bounded tip-only correction against the measured
                    # component length; the multi-view render gate below
                    # and the collision check decide whether to retain it.
                    length=float(np.ptp(cand[:,2]));want=float(o["target_length"])
                    f=float(np.clip(want/max(.001,length),.96,1.04))
                    cand[:,2]+=(cand[:,2]-float(cand[:,2].max()))*(f-1)*root
                if penetrations(o,cand)<=penetrations(o,V) and np.max(np.linalg.norm(cand-V,axis=1))>1e-6:
                    setv(o,cand);changed+=1
            if not changed:trials.append({"iteration":attempt+1,"accepted":False,"reason":"no collision-safe correction"});break
            nextmask,nextscores=measure("trial"+str(attempt+1))
            ok=bool(np.mean(list(nextscores.values()))>np.mean(list(scores.values()))+.0001 and all(nextscores[n]>=scores[n]-.001 for n in scores))
            trials.append({"iteration":attempt+1,"before":scores,"trial":nextscores,"accepted":ok})
            if ok:masks,scores=nextmask,nextscores
            else:
                for o,V in backup.items():setv(o,V)
                break
        for hd in hairdata:
            n=hd["name"];items.extend([(diagnostic(initial_masks[n],expected[n]),n+" BEFORE %.1f%%"%(100*initial[n])),(diagnostic(masks[n],expected[n]),n+" AFTER %.1f%%"%(100*scores[n]))])
    finally:
        for o,x in prev.items():o.hide_render=x
        for o,ms in mats.items():
            for i,m in enumerate(ms):o.data.materials[i]=m
        scene.world.color=world
    # Also compare the actual textured assembled render and registered
    # hair-only source at the same camera and scale.
    for hd in hairdata:
        if hd["name"] not in ("front","left90","right90","back"):continue
        n=hd["name"];actual=render("p395_hair_textured_"+n+".jpg",hd["angle"],flat=True).convert("RGB")
        ref=Image.fromarray(hd["rgb"]).convert("RGB").transform((512,512),Image.Transform.AFFINE,affines[n],Image.Resampling.BICUBIC)
        overlay=Image.composite(Image.blend(actual,ref,.5),actual,Image.fromarray(expected[n].astype(np.uint8)*255))
        items.extend([(ref,n+" SOURCE"),(actual,n+" MODEL"),(overlay,n+" 50% OVERLAY")])
    montage(items,"p393_hair_overlay.jpg",cols=4,cell=320)
    rx,ry=scene.render.resolution_x,scene.render.resolution_y
    try:
        scene.render.resolution_x=scene.render.resolution_y=1024
        close=[]
        for a,n,c in ((0,"fringe",(0,0,.81)),(90,"side_left",(0,0,.64)),(270,"side_right",(0,0,.64)),(0,"hairline",(0,0,.88))):
            im=render("closeup_"+n+".jpg",a,center=c,zoom=.68)
            close.append((im,n+" close-up"))
        close.append((render("closeup_crown.jpg",0,e=65,center=(0,0,.85),zoom=.68),"crown close-up"))
        close.append((render("closeup_back.jpg",180,center=(0,0,.70),zoom=.68),"back close-up"))
        montage(close,"p395_closeup_review.jpg",cols=2,cell=768)
    finally:scene.render.resolution_x=rx;scene.render.resolution_y=ry
    final_dims={}
    for o in parts:
        if "target_length" not in o:continue
        V=np.array([tuple(v.co) for v in o.data.vertices])
        final_dims[o.name]={"target_length":float(o["target_length"]),"actual_length":float(np.ptp(V[:,2])),"relative_length_error":float(abs(np.ptp(V[:,2])-o["target_length"])/max(.001,o["target_length"]))}
    (O/"p393_hair_iou.json").write_text(json.dumps({"before":initial,"after":scores,"trials":trials,"source":"face-excluded SAM2 masks from original full portraits; visible occlusion rendered","source_feature_measurements":"p399_feature_measurements.json","final_dimensions":final_dims,"quality90":all(v>=.9 for v in scores.values())},indent=2))
    return scores

def fit_observed_ear_boundaries(parts,views,O):
    # All post-regression geometry is checked against the same native
    # source evidence. This is a source-constrained deformation, not an
    # ear visibility percentage or a character-specific mesh deletion.
    evidence=json.loads((O/"p398_ear_source_audit.json").read_text())
    result={}
    for n,angle in (("left90",90),("right90",270)):
        if not evidence.get(n,{}).get("reliable"):continue
        mask=np.asarray(Image.open(O/("p398_ear_"+n+"_exposed.png")).convert("L"))>0
        if not mask.any():continue
        vv=views[n];aa=math.radians(angle);ax=np.array([math.cos(aa),math.sin(aa),0.]);dr=np.array([math.sin(aa),-math.cos(aa),0.])
        dist,idx=ndi.distance_transform_edt(mask,return_indices=True)
        # Use actual skin depth so a hair strand behind the visible ear
        # is not deformed just because its projected coordinates overlap.
        skin=bpy.data.objects["Character_skin_continuous"]
        sv=[skin.matrix_world@x.co for x in skin.data.vertices]
        sf=[tuple(x.vertices) for x in skin.data.polygons]
        st=BVHTree.FromPolygons(sv,sf,all_triangles=False)
        rec={}
        for ob in parts:
            V=np.array([tuple(ob.matrix_world@x.co) for x in ob.data.vertices]);orig=V.copy()
            if not len(V):continue
            for it in range(3):
                px=vv["cx"]+(V@ax)*vv["h"];py=vv["q"]["top"]+(1-V[:,2])*vv["h"]
                ii=np.rint(py).astype(int);jj=np.rint(px).astype(int)
                valid=(ii>=0)&(ii<mask.shape[0])&(jj>=0)&(jj<mask.shape[1])&((V@dr)>.02)
                ids=np.flatnonzero(valid);ids=ids[mask[ii[ids],jj[ids]]]
                shift=np.zeros_like(V);count=0
                for j in ids:
                    p=V[j];hit,_,_,_=st.ray_cast(Vector(p+dr*2),Vector(-dr),4)
                    if hit is None or float((p-np.array(hit))@dr)<-.002:continue
                    y,x=ii[j],jj[j];du=float(idx[1,y,x]-px[j]);dy=float(idx[0,y,x]-py[j]);norm=max(1.,math.hypot(du,dy))
                    shift[j]=(ax*du+np.array([0,0,-dy]))*(1+.8/norm)/vv["h"];count+=1
                if it==0:rec[ob.name]={"source_overlap_vertices_before":count}
                if not count:break
                # Smooth over the mesh graph; do not create a disconnected
                # edge or erase a part. Bound movement in normalized head units.
                e=np.array([tuple(x.vertices) for x in ob.data.edges],int)
                if len(e):
                    ea=np.r_[e[:,0],e[:,1]];eb=np.r_[e[:,1],e[:,0]]
                    deg=np.maximum(1,np.bincount(ea,minlength=len(V)))[:,None]
                    for _ in range(2):
                        mean=np.zeros_like(shift);np.add.at(mean,ea,shift[eb]);mean/=deg
                        shift=.70*shift+.30*mean
                new=V+shift;delta=new-orig;length=np.linalg.norm(delta,axis=1)
                V=orig+delta*np.minimum(1,.065/np.maximum(length,1e-8))[:,None]
            for j,x in enumerate(ob.data.vertices):x.co=ob.matrix_world.inverted()@Vector(V[j])
            ob.data.update()
            rec.setdefault(ob.name,{})["max_adjustment"]=float(np.linalg.norm(V-orig,axis=1).max())
        result[n]=rec
    (O/"p398_ear_part_fit.json").write_text(json.dumps(result,indent=2))
    return result


def conform_measured_ear_topology(parts,views,O):
    # The regional guide solver already fits measured masks. Resolve any
    # residual topology outside those masks using source pixels and actual
    # depth, not an arbitrary ear-exposure target. Keep raw masks/audit.
    evidence=json.loads((O/"p398_ear_source_audit.json").read_text())
    skin=bpy.data.objects["Character_skin_continuous"]
    st=BVHTree.FromPolygons([skin.matrix_world@x.co for x in skin.data.vertices],[tuple(x.vertices) for x in skin.data.polygons],all_triangles=False)
    report={}
    for n,angle in (("left90",90),("right90",270)):
        if not evidence.get(n,{}).get("reliable"):continue
        vv=views[n];aa=math.radians(angle);ax=np.array([math.cos(aa),math.sin(aa),0.]);dr=np.array([math.sin(aa),-math.cos(aa),0.])
        observed=np.asarray(Image.open(O/("p398_ear_"+n+"_exposed.png")).convert("L"))>0
        samples=[]
        for y,x in np.argwhere(observed):
            for dx in (-.42,-.21,0.,.21,.42):
                for dy in (-.42,-.21,0.,.21,.42):
                    u=(x+dx-vv["cx"])/vv["h"];z=1-(y+dy-vv["q"]["top"])/vv["h"]
                    origin=Vector(ax*u+dr*3+np.array([0.,0.,z]))
                    hit,_,_,depth=st.ray_cast(origin,Vector(-dr),6)
                    if hit is not None:samples.append((origin,depth))
        result={}
        for ob in parts:
            original=len(ob.data.polygons);removed=0
            for iteration in range(16 if "_ear_cover_" in ob.name or "_ear_back_" in ob.name else 4):
                if not len(ob.data.polygons):break
                bt=BVHTree.FromPolygons([ob.matrix_world@x.co for x in ob.data.vertices],[tuple(x.vertices) for x in ob.data.polygons],all_triangles=False)
                invalid=set()
                for origin,depth in samples:
                    hit,_,idx,d=bt.ray_cast(origin,Vector(-dr),max(.001,depth-.001))
                    if hit is not None and idx is not None:invalid.add(idx)
                if not invalid:break
                # Don't discard an entire strand/part or unobserved areas.
                if len(invalid)>=len(ob.data.polygons)*.85:break
                bm=bmesh.new();bm.from_mesh(ob.data);bm.faces.ensure_lookup_table()
                bmesh.ops.delete(bm,geom=[bm.faces[i] for i in sorted(invalid)],context="FACES_ONLY")
                loose=[x for x in bm.verts if not x.link_faces]
                if loose:bmesh.ops.delete(bm,geom=loose,context="VERTS")
                bm.normal_update();bm.to_mesh(ob.data);bm.free();ob.data.update()
                removed+=len(invalid)
            result[ob.name]={"source_contradicting_faces_clipped":removed,"faces_before":original,"faces_after":len(ob.data.polygons),"source_samples":len(samples)}
            assert len(ob.data.polygons)>0,(n,ob.name,"source-constrained hair part empty")
        report[n]=result
    (O/"p398_ear_topology_audit.json").write_text(json.dumps(report,indent=2))
    return report


def inspect_groom_components(parts,O):
    report={}
    for ob in parts:
        bm=bmesh.new();bm.from_mesh(ob.data)
        loose=[p for p in bm.verts if not p.link_faces]
        loose_count=len(loose)
        if loose:bmesh.ops.delete(bm,geom=loose,context="VERTS")
        unseen=set(bm.faces);areas=[];sizes=[]
        while unseen:
            seed=unseen.pop();stack=[seed];area=0.;count=0
            while stack:
                f=stack.pop();area+=f.calc_area();count+=1
                for e in f.edges:
                    for p in e.link_faces:
                        if p in unseen:unseen.remove(p);stack.append(p)
            areas.append(float(area));sizes.append(count)
        # Only truly degenerate disconnected components are faults.
        tiny=sum(1 for x,c in zip(areas,sizes) if x<1e-7 or c<3)
        bm.normal_update();bm.to_mesh(ob.data);bm.free();ob.data.update()
        report[ob.name]={"loose_vertices_removed":loose_count,"connected_components":len(areas),"tiny_components":tiny,"min_component_area":min(areas,default=0.),"post_cut_faces":0}
    result={"parts":report,"passed_proxy":bool(all(x["tiny_components"]==0 for x in report.values()))}
    (O/"p398_groom_components_audit.json").write_text(json.dumps(result,indent=2))
    return result

def rig(parts,movable,scene):
    arm=bpy.data.armatures.new("P393 independent hair rig");rig=bpy.data.objects.new("Character_hair_rig",arm);scene.collection.objects.link(rig)
    bpy.ops.object.select_all(action="DESELECT");rig.select_set(True);bpy.context.view_layer.objects.active=rig;bpy.ops.object.mode_set(mode="EDIT")
    root=arm.edit_bones.new("hair_root");root.head=(0,0,.8);root.tail=(0,0,1)
    chains={}
    for o in parts:
        if not movable[o.name]:continue
        V=np.array([tuple(v.co) for v in o.data.vertices]);top=float(V[:,2].max());bot=float(V[:,2].min())
        if top-bot<.025:continue
        q=[]
        for t in (0,.33,.67,1):
            z=top-(top-bot)*t;ids=np.argsort(abs(V[:,2]-z))[:max(8,len(V)//50)];p=V[ids].mean(axis=0);p[2]=z;q.append(p)
        parent=root;names=[]
        for i in range(3):
            bone=arm.edit_bones.new(o.name+"_sway_"+str(i));bone.head=q[i];bone.tail=q[i+1];bone.parent=parent;bone.use_connect=i>0;names.append(bone.name);parent=bone
        chains[o.name]=(names,top,bot)
    bpy.ops.object.mode_set(mode="OBJECT")
    for o in parts:
        o.parent=rig;mod=o.modifiers.new("Hair sway","ARMATURE");mod.object=rig
        rootvg=o.vertex_groups.new(name="hair_root")
        if o.name not in chains:rootvg.add(list(range(len(o.data.vertices))),1,"REPLACE");continue
        names,top,bot=chains[o.name];groups=[rootvg]+[o.vertex_groups.new(name=n) for n in names]
        for v in o.data.vertices:
            t=float(np.clip((top-v.co.z)/max(.001,top-bot),0,1))
            # Keep scalp-attached upper section pinned. Only distal hair sways.
            # Rear crown is scalp-attached over most of its length.
            # Keep that region rigid; allow only the distal posterior edge
            # to move, with lower leverage than genuinely hanging locks.
            pin=.78 if o.name.endswith("_rear_base") else (.46 if "_ear_back_" in o.name else .28)
            t=float(np.clip((t-pin)/(1-pin),0,1));t=t*t*(3-2*t)*3
            if o.name.endswith("_rear_base"):t*=.42
            i=min(2,int(t));f=t-i;groups[i].add([v.index],1-f,"REPLACE");groups[i+1].add([v.index],f,"REPLACE")
    # No dynamic clearance validation yet; animation amplitude is zero until
    # a safe motion is evaluated. Bones remain accessible in GLB.
    rig["safe_sway_amplitude_proxy"]=0.
    return rig,chains


def smooth_expression_mesh(headV,headF,morphs,lm3,slit_boundary,seam,O):
    # Smooth differential deformation, not the entire expression or the
    # neutral likeness. Preserve eyelid/lip curves and all seam vertices.
    V=np.asarray(headV,float);edges=set()
    for f in headF:
        for i,j in enumerate(f):
            k=f[(i+1)%len(f)]
            if j!=k:edges.add(tuple(sorted((j,k))))
    ee=np.array(sorted(edges),int);aa=np.r_[ee[:,0],ee[:,1]];bb=np.r_[ee[:,1],ee[:,0]]
    deg=np.maximum(1,np.bincount(aa,minlength=len(V)))[:,None]
    def avg(x):
        out=np.zeros_like(x);np.add.at(out,aa,x[bb]);return out/deg
    protect_ids=[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246,263,249,390,373,374,380,381,382,362,398,384,385,386,387,388,466,61,185,40,39,37,0,267,269,270,409,291,308,415,310,311,312,13,14,78,17,84,91,1,4,98,327,152]
    d=cKDTree(lm3[protect_ids]).query(V)[0];weight=(1-np.exp(-.5*(d/.011)**2))*np.clip((V[:,2]-seam)/.035,0,1)
    weight[np.asarray(slit_boundary,int)]=0.
    L=np.linalg.norm(V[ee[:,0]]-V[ee[:,1]],axis=1);valid=(L>1e-5)&(weight[ee].min(axis=1)>.45)
    def metric(x):
        T=np.linalg.norm((V+x)[ee[:,0]]-(V+x)[ee[:,1]],axis=1)
        return float(np.quantile(np.abs(np.log(np.maximum(T[valid],1e-7)/L[valid])),.95)) if valid.any() else 0.
    result={}
    for name,x in list(morphs.items()):
        if name.startswith(("blink","close_")):continue
        x=np.asarray(x,float);base=x.copy();score=metric(base);best=base;best_score=score
        for lam in (.15,.30,.45):
            q=base.copy()
            for _ in range(6):
                delta=avg(q)-q;mag=np.linalg.norm(delta,axis=1)
                delta*=np.minimum(1,.002/np.maximum(mag,1e-8))[:,None]
                q+=lam*weight[:,None]*delta
            shift=q-base;mag=np.linalg.norm(shift,axis=1);q=base+shift*np.minimum(1,.005/np.maximum(mag,1e-8))[:,None]
            v=metric(q)
            if v<best_score:best=q;best_score=v
        morphs[name]=best
        result[name]={"p95_edge_log_strain_before":score,"after":best_score,"accepted":bool(best_score<score),"max_adjustment":float(np.linalg.norm(best-base,axis=1).max())}
    (O/"p395_expression_mesh.json").write_text(json.dumps(result,indent=2));return result
