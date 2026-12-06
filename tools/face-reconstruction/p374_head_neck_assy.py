"""P366 eye assembly on P365 base. Blender only, one eye then its lids, then other eye.
Original native landmarks are manually read, not calibrated 3D. No release approval."""
import bpy, bmesh, math, json, runpy, traceback, os, subprocess, tempfile
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from PIL import Image,ImageDraw,ImageOps
import numpy as np
from scipy.interpolate import PchipInterpolator
O=Path("work/p361"); E=O/"p374"; E.mkdir(parents=True,exist_ok=True)
A={"revision":"P374","status":"failure","quality_pass":False,"releaseApproved":False,"parts":[]}
def save(): (E/"audit.json").write_text(json.dumps(A,indent=2))
def material(name,color):
    m=bpy.data.materials.new(name);m.diffuse_color=(*color,1);m.use_nodes=True
    b=m.node_tree.nodes.get("Principled BSDF");b.inputs["Base Color"].default_value=(*color,1);b.inputs["Roughness"].default_value=.48
    return m
def mesh(name,verts,faces,mats):
    m=bpy.data.meshes.new(name);m.from_pydata(verts,[],faces);m.update()
    o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    for mat in mats:m.materials.append(mat)
    bm=bmesh.new();bm.from_mesh(m);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(m);bm.free()
    for f in m.polygons:f.use_smooth=True
    return o
def montage(items,path,cols=4,cell=400):
    im=Image.new("RGB",(cols*cell,math.ceil(len(items)/cols)*(cell+24)),(32,32,35));d=ImageDraw.Draw(im)
    for i,(pic,label) in enumerate(items):
        pic=ImageOps.contain(pic.convert("RGB"),(cell,cell));x=i%cols*cell;y=i//cols*(cell+24)
        im.paste(pic,(x+(cell-pic.width)//2,y+(cell-pic.height)//2));d.text((x+5,y+cell+3),label,fill="white")
    im.save(path,quality=95)
def main():
    base=json.loads((O/"audit.json").read_text())
    assert base["revision"]=="P372_BASE" and base["dimension_test"]["passed"]
    assert all(v["rendered_mask_iou"]>=.90 and v["jaw_region_iou"]>=.90 for v in base["actual_render_overlay"]["views"].values())
    bpy.ops.wm.open_mainfile(filepath=str((O/"head_base_INCOMPLETE.blend").resolve()))
    head=bpy.data.objects["Character_head_base_ONLY"]
    A["base_gate"]=True;A["base_dimension_test"]=base["dimension_test"];save()
    p=runpy.run_path("tools/face-reconstruction/p372_common_input.py",run_name="p366_source")
    native=Path("work/p360/native")
    src=Image.open(native/"bald_front.png").convert("RGB"); q=p["prepare"](src,"bald")
    h=q["bottom"]-q["top"];cx=float(np.median(q["center"][145:365]))
    # Shared template eye search, in native source coordinates. No character
    # specific eye landmarks or donor mesh. Search ROIs are template priors,
    # not final dimensions. Reject low-contrast ambiguous input.
    from scipy.ndimage import gaussian_filter as gf
    rgb=np.asarray(src,dtype=np.float32);hh,ww=rgb.shape[:2]
    lum=rgb.mean(axis=2);detail=gf(lum,max(.8,h*.025))-lum
    raw={};detection={}
    for side,xrange in (("L",(.24,.48)),("R",(.52,.78))):
        x0,x1=[round(ww*t) for t in xrange];y0,y1=[round(hh*t) for t in (.375,.49)]
        yy,xx=np.mgrid[y0:y1,x0:x1]
        response=np.maximum(0,detail[y0:y1,x0:x1])*q["mask"][y0:y1,x0:x1]
        # Bias toward iris interior, not brows or the edge of the head.
        prior=np.exp(-.5*((xx-(x0+x1-1)/2)/max(1,(x1-x0)*.28))**2-.5*((yy-hh*.425)/max(1,hh*.035))**2)
        score=response*prior;assert float(score.max())>=4,side+" ambiguous eye contrast"
        iy,ix=np.unravel_index(np.argmax(score),score.shape);icx=float(x0+ix);icy=float(y0+iy)
        # Horizontal evidence from local contrast of the eye band. A broad
        # template prior is used only to constrain noisy native observations.
        band=detail[max(y0,round(icy-hh*.025)):min(y1,round(icy+hh*.026)),x0:x1]
        sal=np.maximum(0,band).max(axis=0);ids=np.flatnonzero(sal>=max(3,float(sal.max())*.22))
        lo=float(x0+ids.min()) if len(ids) else icx-h*.065
        hi=float(x0+ids.max()) if len(ids) else icx+h*.065
        lo=max(icx-h*.105,min(icx-h*.048,lo));hi=min(icx+h*.105,max(icx+h*.048,hi))
        # Vertical contrast around the detected iris supplies aperture height.
        cy0=max(y0,round(icy-h*.045));cy1=min(y1,round(icy+h*.045)+1)
        region=detail[cy0:cy1,max(x0,round(icx-h*.035)):min(x1,round(icx+h*.035)+1)]
        assert region.size
        rs=np.maximum(0,region).mean(axis=1);ids=np.flatnonzero(rs>=max(2,float(rs.max())*.20))
        up=max(h*.017,min(h*.045,icy-(cy0+ids.min()))) if len(ids) else h*.026
        dn=max(h*.014,min(h*.038,cy0+ids.max()-icy)) if len(ids) else h*.020
        ax=np.linspace(lo,hi,5);arc=np.sin(np.linspace(0,math.pi,5))
        raw[side]={"upper":[(float(x),float(icy-up*a)) for x,a in zip(ax,arc)],"lower":[(float(x),float(icy+dn*a)) for x,a in zip(ax,arc)],"iris":[icx,icy]}
        detection[side]={"contrast_peak":float(score.max()),"roi_native":[x0,y0,x1,y1],"estimated_opening_width_native":hi-lo,"estimated_opening_height_native":up+dn,"inferred_from_contrast_not_manual_trace":True}
    A["eye_detection"]=detection
    save()
    # L/R names here correspond to the viewer image; explicitly recorded.
    A["landmarks_native"]=raw;A["coordinate_convention"]="L/R are image sides; physical depths inferred";A["native_reference_height_px"]=int(h)
    ref=src.resize((src.width*4,src.height*4),Image.Resampling.NEAREST);dr=ImageDraw.Draw(ref)
    for side,lm in raw.items():
        for key,col in (("upper",(255,190,70)),("lower",(60,230,200))):
            dr.line([(x*4,y*4) for x,y in lm[key]],fill=col,width=2)
        x,y=lm["iris"];dr.ellipse((x*4-4,y*4-4,x*4+4,y*4+4),outline="white",width=2)
    montage([(ref,"front native contrast-based estimated landmarks"),(Image.open(native/"detail_eye.png"),"iris detail"),(Image.open(native/"detail_eyelid.png"),"lid detail")],E/"eye_parts_source_review.jpg",cols=3)
    # P370: correct underlying surface before sockets and independent lids.
    # Verify the radial UV grid rather than assuming a mesh with donor anatomy.
    from scipy.ndimage import gaussian_filter, map_coordinates, distance_transform_edt, binary_erosion
    H,N=192,384
    points=np.asarray([tuple(v.co) for v in head.data.vertices],dtype=np.float64)
    assert len(points)==H*N+2
    grid=points[:H*N].reshape(H,N,3).copy()
    assert np.max(np.abs(grid[:,:,2]-np.linspace(0,1,H)[:,None]))<1e-5
    uv_layer=head.data.uv_layers.active
    for poly in list(head.data.polygons)[::389]:
        for li in poly.loop_indices:
            vi=head.data.loops[li].vertex_index
            if vi>=H*N:continue
            uv=uv_layer.data[li].uv
            assert abs(float(uv.y)-(vi//N)/(H-1))<1e-5
            assert abs(((float(uv.x)-(vi%N)/N+.5)%1)-.5)<1e-5
    angles=p["ANGLES"];viewdata={}
    for n,a in angles.items():
        sq=p["prepare"](Image.open(native/("bald_"+n+".png")),"bald")
        sh=sq["bottom"]-sq["top"];scx=float(np.median(sq["center"][145:365]))
        m=np.asarray(Image.open(O/"part_masks"/(n+"_base_shape.png")).convert("L"))>127
        sk=np.asarray(Image.open(O/"part_masks"/(n+"_head_skin.png")).convert("L"))>127
        l=[];r=[]
        for z0 in np.linspace(0,1,H):
            row=int(np.clip(round(sq["top"]+sh*(1-z0)),0,m.shape[0]-1))
            xx=np.flatnonzero(m[row]);l.append((xx[0]-scx)/sh if len(xx) else np.nan);r.append((xx[-1]-scx)/sh if len(xx) else np.nan)
        l=np.array(l);r=np.array(r);ok=np.isfinite(l)&np.isfinite(r);ix=np.arange(H)
        l=np.interp(ix,ix[ok],l[ok]);r=np.interp(ix,ix[ok],r[ok])
        viewdata[n]={"q":sq,"h":sh,"cx":scx,"a":a,"d":np.array([math.cos(math.radians(a)),math.sin(math.radians(a))]),"base":m,"skin":sk,"lo":l,"hi":r}
    def profiles(g):
        out={}
        for n,v in viewdata.items():
            pr=g[:,:,:2]@v["d"];l=pr.min(axis=1);r=pr.max(axis=1)
            i=np.maximum(0,np.minimum(r,v["hi"])-np.maximum(l,v["lo"])).sum()
            u=(np.maximum(r,v["hi"])-np.minimum(l,v["lo"])).sum()
            out[n]=float(i/max(u,1e-9))
        return out
    def roughness(g):
        xy=g[:,:,:2];angular=np.roll(xy,1,axis=1)-2*xy+np.roll(xy,-1,axis=1)
        axial=xy[:-2]-2*xy[1:-1]+xy[2:]
        return float(np.mean(angular**2)+np.mean(axial**2))
    initial=profiles(grid);base_rough=roughness(grid);best=grid.copy();best_r=base_rough;trials=[]
    # Preserve measured row extents while reducing angular ridges and abrupt
    # movement of section centers. Keep the aperture fitting later in Assy.
    for sz,st,mix in ((1.2,3.,.45),(2.,5.,.65),(3.,8.,.8),(4.,10.,.9)):
        cand=grid.copy()
        for axis in (0,1):
            old=grid[:,:,axis];sm=gaussian_filter(old,(sz,st),mode=("nearest","wrap"))
            v=(1-mix)*old+mix*sm
            # Smooth size changes gently, not a pointwise exact fit to noise.
            oldmid=(old.max(axis=1)+old.min(axis=1))/2
            oldspan=np.ptp(old,axis=1)
            from scipy.ndimage import gaussian_filter1d
            targetspan=.85*oldspan+.15*gaussian_filter1d(oldspan,sz)
            targetmid=.70*oldmid+.30*gaussian_filter1d(oldmid,sz)
            vm=(v.max(axis=1)+v.min(axis=1))/2
            v=(v-vm[:,None])*targetspan[:,None]/np.maximum(np.ptp(v,axis=1)[:,None],1e-8)+targetmid[:,None]
            cand[:,:,axis]=v
        cand[0]=grid[0];cand[-1]=grid[-1]
        pp=profiles(cand);rr=roughness(cand)
        keep=all(pp[n]>=max(.90,initial[n]-.006) for n in pp) and rr<best_r
        trials.append({"sigma_z":sz,"sigma_angle":st,"blend":mix,"profile_proxy_iou":pp,"roughness":rr,"accepted":keep})
        if keep:best=cand;best_r=rr
    # Re-form jaw/neck cross-sections from dense native silhouette measurements.
    # A continuous oval/superellipse family replaces angular radial peaks;
    # use candidate selection with separate jaw, chin and neck region gates.
    from scipy.ndimage import gaussian_filter1d
    zrows=np.linspace(0,1,H);theta=np.arange(N)*2*np.pi/N
    lower_regions={"chin_tip":(.22,.31),"jaw_angle":(.31,.43),"under_chin":(.15,.25),"neck_join":(.07,.19)}
    def local_metrics(g):
        result={}
        for n,v in viewdata.items():
            pr=g[:,:,:2]@v["d"];l=pr.min(axis=1);r=pr.max(axis=1)
            result[n]={}
            for k,(za,zb) in lower_regions.items():
                ids=(zrows>=za)&(zrows<=zb)
                inter=np.maximum(0,np.minimum(r,v["hi"])-np.maximum(l,v["lo"]))
                union=np.maximum(r,v["hi"])-np.minimum(l,v["lo"])
                result[n][k]={"iou":float(inter[ids].sum()/max(1e-9,union[ids].sum())),"edge_mae":float(np.mean(np.abs(l[ids]-v["lo"][ids])+np.abs(r[ids]-v["hi"][ids]))/2)}
        return result
    orig_local=local_metrics(grid)
    prior=best.copy()
    def jaw_energy(g):
        idx=(zrows>=.07)&(zrows<=.44)
        a=g[idx,:,:2];d2=a[2:]-2*a[1:-1]+a[:-2]
        dtheta=np.roll(a,1,axis=1)-2*a+np.roll(a,-1,axis=1)
        return float(np.mean(d2**2)+np.mean(dtheta**2))
    baseline_jaw_energy=jaw_energy(grid);local_trials=[];winning=None
    # Source front gives X limits; independent side views jointly give Y
    # limits in registered coordinates. Crown height is retained.
    front=viewdata["front"];left=viewdata["left90"];right=viewdata["right90"]
    lx,hx=front["lo"],front["hi"];ly=(left["lo"]-right["hi"])/2;hy=(left["hi"]-right["lo"])/2
    def smoothstep(x):x=np.clip(x,0,1);return x*x*(3-2*x)
    lower_blend=smoothstep((zrows-.025)/.075)*smoothstep((.55-zrows)/.12)
    for power in (1.7,1.9,2.1,2.3):
        for sigma in (1.5,2.8,4.0):
            xmid=gaussian_filter1d((lx+hx)/2,sigma);ymid=gaussian_filter1d((ly+hy)/2,sigma)
            xr=np.maximum(.002,gaussian_filter1d((hx-lx)/2,sigma));yr=np.maximum(.002,gaussian_filter1d((hy-ly)/2,sigma))
            sx=np.sign(np.sin(theta))*abs(np.sin(theta))**(2/power)
            sy=-np.sign(np.cos(theta))*abs(np.cos(theta))**(2/power)
            target=np.stack((xmid[:,None]+xr[:,None]*sx,ymid[:,None]+yr[:,None]*sy),axis=2)
            for strength in (.30,.55,.80,1.0):
                cand=prior.copy();w=lower_blend[:,None,None]*strength
                cand[:,:,:2]=(1-w)*prior[:,:,:2]+w*target
                pp=profiles(cand);lm=local_metrics(cand);energy=jaw_energy(cand)
                # Retain source contour and constrain each local region,
                # rather than reward overall silhouette only.
                good=all(pp[n]>=max(.90,initial[n]-.008) for n in pp) and all(m["iou"]>=max(.90,orig_local[n][k]["iou"]-.01) for n,reg in lm.items() for k,m in reg.items())
                err=float(np.mean([m["edge_mae"] for reg in lm.values() for m in reg.values()]))
                cost=err+.20*math.sqrt(energy)
                local_trials.append({"power":power,"sigma":sigma,"strength":strength,"accepted":bool(good and energy<baseline_jaw_energy),"cost":cost,"energy":energy,"regions":lm})
                if good and energy<baseline_jaw_energy and (winning is None or cost<winning[0]):winning=(cost,cand.copy(),len(local_trials)-1)
    # Reconstruct the curved mandibular transition, not a horizontal ring.
    # The original radial grid gives the same z to every point in a row.
    # Warp the sampling height of the existing surface progressively toward
    # the lateral jaw, so the mandibular edge rises from chin toward the ear.
    # Front/side extrema still constrain the candidate, in all five views.
    from scipy.ndimage import map_coordinates
    refgrid=prior.copy()
    # Locate the chin-neck depth transition from the measured sagittal profile.
    depth=gaussian_filter1d((ly+hy)/2,2.0)
    front_edge=gaussian_filter1d(ly,2.0)
    zmask=(zrows>.15)&(zrows<.38)
    transition=int(np.argmax(np.where(zmask,abs(np.gradient(front_edge,zrows)),0)))
    zchin=float(zrows[transition])
    # Source front inner jaw shading indicates a V/U-shaped boundary.
    # Use only as a soft estimate, not a direct 3D measurement.
    fsrc=front["q"];frgb=fsrc["rgb"].astype(float).mean(axis=2)
    fh=front["h"];fc=front["cx"];fy=fsrc["top"]
    fy0=max(1,int(fy+(1-(zchin+.13))*fh));fy1=min(frgb.shape[0]-1,int(fy+(1-(zchin-.08))*fh))
    grad=np.gradient(gaussian_filter(frgb,(1.1,1.1)),axis=0)
    chin_samples=[]
    for frac in (-.34,-.25,-.16,0,.16,.25,.34):
        px=int(round(fc+frac*fh));px=int(np.clip(px,1,frgb.shape[1]-2))
        if fy1<=fy0:continue
        rr=np.arange(fy0,fy1)
        valid=fsrc["mask"][rr,px]
        if not valid.any():continue
        score=-grad[rr,px];score[~valid]=-1e6
        iy=int(rr[np.argmax(score)])
        if score.max()>2:chin_samples.append({"x_ratio":float((px-fc)/fh),"z":float(1-(iy-fy)/fh),"contrast":float(score.max())})
    cen=[v["z"] for v in chin_samples if abs(v["x_ratio"])<.08]
    sides=[v["z"] for v in chin_samples if abs(v["x_ratio"])>.14]
    rise=float(np.clip(np.median(sides)-np.median(cen),.025,.105)) if cen and sides else .055
    # Test a localized smooth coordinate warp rather than imposing a donor
    # cross section. Preserve the forehead, eyes, neck bottom and topology.
    jj,kk=np.meshgrid(np.arange(H,dtype=float),np.arange(N,dtype=float),indexing="ij")
    lat=np.sin(theta)**2
    # Side and back transitions should not have the same horizontal ledge.
    front_weight=np.maximum(0,np.cos(theta))**.35
    region=np.exp(-((zrows-zchin)/.115)**2)*smoothstep((zrows-.025)/.07)*smoothstep((.53-zrows)/.09)
    warp_trials=[]
    base_error=float(np.mean([v["edge_mae"] for r in orig_local.values() for v in r.values()]))
    for sign in (1.,-1.):
      for strength in (.25,.5,.75,1.,1.25):
        for sigma in (2.,4.,6.):
          shift=sign*rise*strength*region[:,None]*lat[None,:]*front_weight[None,:]
          row=np.clip(jj-shift*(H-1),0,H-1)
          cand=refgrid.copy()
          for ax in (0,1):
            val=map_coordinates(refgrid[:,:,ax],[row,kk],order=1,mode="nearest")
            sm=gaussian_filter(val,(sigma,5.),mode=("nearest","wrap"))
            cand[:,:,ax]=val+(sm-val)*region[:,None]*.65
          # Refit X and Y extents to the original measured profile envelope
          # only partially; preserve changed interior angular shape.
          for ax in (0,1):
            v=cand[:,:,ax];old=refgrid[:,:,ax]
            mid=(v.max(axis=1)+v.min(axis=1))/2
            om=(old.max(axis=1)+old.min(axis=1))/2
            span=np.maximum(np.ptp(v,axis=1),1e-8);osp=np.ptp(old,axis=1)
            adjusted=(v-mid[:,None])*(osp/span)[:,None]+om[:,None]
            cand[:,:,ax]=v+(adjusted-v)*region[:,None]*.80
          pp=profiles(cand);lm=local_metrics(cand);energy=jaw_energy(cand)
          err=float(np.mean([v["edge_mae"] for r in lm.values() for v in r.values()]))
          good=all(pp[n]>=max(.90,initial[n]-.008) for n in pp) and all(m["iou"]>=max(.90,orig_local[n][k]["iou"]-.01) for n,reg in lm.items() for k,m in reg.items())
          # Strong shape alteration alone is not success. Require reduction
          # in roughness and preserve measured region overlap.
          score=err+.20*math.sqrt(energy)
          record={"method":"angular jaw height warp","sign":sign,"strength":strength,"sigma":sigma,"rise_estimated":rise,"cost":score,"energy":energy,"accepted":bool(good and energy<baseline_jaw_energy),"regions":lm}
          warp_trials.append(record)
          if record["accepted"] and (winning is None or score<winning[0]):winning=(score,cand.copy(),len(local_trials)+len(warp_trials)-1)
    local_trials.extend(warp_trials)
    A["jaw_landmark_estimates"]={"transition_z":zchin,"source_shadow_samples":chin_samples,"rise_estimated":rise,"source_depth_not_calibrated":True}
    if winning is not None:best=winning[1]

    # Crown cap reformation: use a continuous taper from last supported
    # wide ring to the apex rather than preserving the radial star ridge.
    crown_best=best.copy();crown_trials=[]
    for begin in (.90,.93,.95):
        j=int(round(begin*(H-1)));cand=best.copy();ring=best[j,:,:2]
        mid=(ring.max(axis=0)+ring.min(axis=0))/2;rxry=np.ptp(ring,axis=0)/2
        apex=best[-1,:,:2].mean(axis=0)
        for k in range(j+1,H):
            t=(k-j)/(H-1-j);fade=smoothstep(t)
            ellipse=mid+np.stack((np.sin(theta)*rxry[0],-np.cos(theta)*rxry[1]),axis=1)
            cap=(1-t)*mid+t*apex+math.sqrt(max(1e-7,1-t*t))*(ellipse-mid)
            cand[k,:,:2]=(1-fade)*best[k,:,:2]+fade*cap
        pp=profiles(cand);ok=all(pp[n]>=max(.90,initial[n]-.008) for n in pp)
        crown_trials.append({"start_z":begin,"accepted":bool(ok),"profile_proxy_iou":pp})
        if ok and roughness(cand)<roughness(crown_best):crown_best=cand
    best=crown_best;best_r=roughness(best)
    A["jaw_regression"]={"source_basis":"native front and two profile silhouettes, normalized to head height; internal depth inferred","baseline":orig_local,"corrected":local_metrics(best),"baseline_energy":baseline_jaw_energy,"corrected_energy":jaw_energy(best),"candidates":local_trials,"chosen":winning[2] if winning is not None else None,"crown_trials":crown_trials,"changed":winning is not None}
    save()
    # Fit the cervical surface independently below the inferred joint.
    # Native front and opposing profile measurements constrain width, depth,
    # and centerline. A soft collar matches the independently fitted head.
    joint_front=float(np.clip(zchin-.045,.105,.215))
    joint_side=float(np.clip(joint_front+.035,.14,.255))
    joint_back=float(np.clip(joint_front+.055,.16,.275))
    seam_z=joint_front+(joint_side-joint_front)*np.sin(theta)**2+(joint_back-joint_front)*np.maximum(0,-np.cos(theta))**2
    before_neck=best.copy()
    neck_trials=[];chosen_neck=None
    def neck_metrics(g):
        pp={}
        for n,v in viewdata.items():
            pr=g[:,:,:2]@v["d"];lo=pr.min(axis=1);hi=pr.max(axis=1)
            ix=(zrows>=.025)&(zrows<=max(.08,joint_front-.025))
            inter=np.maximum(0,np.minimum(hi,v["hi"])-np.maximum(lo,v["lo"]))
            union=np.maximum(hi,v["hi"])-np.minimum(lo,v["lo"])
            pp[n]=float(inter[ix].sum()/max(1e-8,union[ix].sum()))
        return pp
    original_neck=neck_metrics(before_neck)
    for nsigma in (1.,2.,3.5,5.):
        for strength in (.25,.5,.75,1.):
            xm=gaussian_filter1d((lx+hx)/2,nsigma);ym=gaussian_filter1d((ly+hy)/2,nsigma)
            xr=np.maximum(.005,gaussian_filter1d((hx-lx)/2,nsigma));yr=np.maximum(.005,gaussian_filter1d((hy-ly)/2,nsigma))
            ellipse=np.stack((xm[:,None]+xr[:,None]*np.sin(theta),ym[:,None]-yr[:,None]*np.cos(theta)),axis=2)
            w=smoothstep((seam_z[None,:]-zrows[:,None])/.065)*strength
            cand=before_neck.copy();cand[:,:,:2]=(1-w[:,:,None])*before_neck[:,:,:2]+w[:,:,None]*ellipse
            met=neck_metrics(cand);pp=profiles(cand)
            # Existing full-head and local jaw tests still apply to Assy.
            keep=all(v>=max(.90,original_neck[n]-.008) for n,v in met.items()) and all(v>=max(.90,initial[n]-.008) for n,v in pp.items())
            metric=float(np.mean(list(met.values())))
            neck_trials.append({"sigma":nsigma,"strength":strength,"neck_iou":met,"full_profile_iou":pp,"accepted":bool(keep)})
            if keep and (chosen_neck is None or metric>chosen_neck[0]):chosen_neck=(metric,cand,len(neck_trials)-1)
    if chosen_neck is not None:best=chosen_neck[1]
    best_r=roughness(best)
    A["neck_independent_fit"]={"source":"front and opposing profiles","joint_front_z":joint_front,"joint_side_z":joint_side,"joint_back_z":joint_back,"baseline":original_neck,"selected":chosen_neck[2] if chosen_neck else None,"corrected":neck_metrics(best),"candidates":neck_trials,"changed":bool(chosen_neck is not None and np.max(abs(best-before_neck))>1e-6),"depth_inferred":True}
    save()
    for i,co in enumerate(best.reshape(-1,3)):head.data.vertices[i].co=tuple(co)
    head.data.vertices[H*N].co=tuple(best[0].mean(axis=0))
    head.data.vertices[H*N+1].co=(float(best[-1,:,0].mean()),float(best[-1,:,1].mean()),1.0002)
    head.data.update()
    A["surface_regression"]={"baseline_profile_proxy_iou":initial,"corrected_profile_proxy_iou":profiles(best),"baseline_roughness":base_rough,"corrected_roughness":best_r,"trials":trials,"changed":bool(best_r<base_rough),"metric_note":"profile proxy only; actual five-view Assy rerender gate retained"}
    save()
    # Replace hard rectangular masks and nearest-colour filling with
    # confidence-weighted skin extrapolation. Deferred parts are never baked
    # as substitutes for their eventual meshes. The source stays unchanged.
    clean_views={};clean_items=[]
    for n,v in viewdata.items():
        sq=v["q"];rgb=sq["rgb"].astype(np.float32);hh,ww=rgb.shape[:2]
        Y0,X0=np.mgrid[0:hh,0:ww];Y0=Y0/max(hh-1,1);X0=X0/max(ww-1,1)
        safe=v["skin"].copy() & sq["mask"]
        # Use the actual source pixels in valid skin, with only a one-pixel
        # feather at region boundaries. No character-specific color cutoffs.
        assert safe.sum()>100,n+" insufficient source skin"
        # Normalized Gaussian interpolation at several scales, preserving
        # observed pixels, then feather boundaries over 1.5 native pixels.
        est=np.zeros_like(rgb);found=np.zeros(safe.shape,bool)
        for sigma in (2.,4.,8.,16.,32.,64.):
            w=gaussian_filter(safe.astype(np.float32),sigma)
            use=(~found)&(w>.025)
            for ch in range(3):
                g=gaussian_filter(rgb[:,:,ch]*safe,sigma)
                est[:,:,ch][use]=g[use]/w[use]
            found|=use
        est[~found]=np.median(rgb[safe],axis=0)
        alpha=np.clip(distance_transform_edt(safe)/1.0,0,1).astype(np.float32)
        clean=rgb*alpha[:,:,None]+est*(1-alpha[:,:,None])
        clean=np.clip(clean,0,255).astype(np.uint8)
        clean_path=E/("skin_source_"+n+".png");Image.fromarray(clean).save(clean_path)
        clean_views[n]={"rgb":clean.astype(np.float32),"safe":safe,"path":clean_path,"observed_fraction":float(safe.sum()/max(1,sq["mask"].sum()))}
        clean_items.extend([(Image.fromarray(sq["rgb"]),n+" original"),(Image.fromarray(safe.astype(np.uint8)*255),n+" observed skin"),(Image.fromarray(clean),n+" skin extrapolation")])
    montage(clean_items,E/"skin_source_review.jpg",cols=3,cell=360)
    # Actual corrected radial geometry determines the 4K UV projection.
    # Normals weight front-facing views; observed source skin is preferred.
    W,T=4096,1024
    radial=np.arange(W)*N/W;vertical=np.linspace(H-1,0,T)
    yi,xi=np.meshgrid(vertical,radial,indexing="ij")
    X=map_coordinates(best[:,:,0],[yi,xi],order=1,mode="grid-wrap").astype(np.float32)
    Y=map_coordinates(best[:,:,1],[yi,xi],order=1,mode="grid-wrap").astype(np.float32)
    Z=yi.astype(np.float32)/(H-1)
    tangent=np.roll(best,-1,axis=1)-np.roll(best,1,axis=1)
    dz=np.gradient(best,axis=0);norm=np.cross(tangent,dz)
    norm/=np.maximum(np.linalg.norm(norm,axis=2,keepdims=True),1e-9)
    NX=map_coordinates(norm[:,:,0],[yi,xi],order=1,mode="grid-wrap").astype(np.float32)
    NY=map_coordinates(norm[:,:,1],[yi,xi],order=1,mode="grid-wrap").astype(np.float32)
    accum=np.zeros((T,W,3),np.float32);den=np.zeros((T,W),np.float32);observed=np.zeros((T,W),np.float32)
    for n,v in viewdata.items():
        sq=v["q"];a=math.radians(v["a"]);d=v["d"];sh=v["h"];scx=v["cx"]
        sx=scx+sh*(X*d[0]+Y*d[1]);sy=sq["top"]+sh*(1-Z)
        normal=np.maximum(0,NX*math.sin(a)-NY*math.cos(a))
        # Retain weak angular fallback near crown where horizontal normal vanishes.
        az=np.maximum(0,np.cos(radial*2*np.pi/N-a))[None,:]
        facing=(.85*normal+.15*az)**9
        # Source mask excludes all background and deferred parts. Inferred
        # cleaned skin is lower confidence, but blends without hard seams.
        sv=map_coordinates(clean_views[n]["safe"].astype(np.float32),[sy,sx],order=1,mode="constant",cval=0)
        bv=map_coordinates(v["base"].astype(np.float32),[sy,sx],order=1,mode="constant",cval=0)
        w=(.015+.985*sv)**2*facing*(.02+.98*bv)
        for ch in range(3):
            color=map_coordinates(clean_views[n]["rgb"][:,:,ch],[sy,sx],order=1,mode="nearest")
            accum[:,:,ch]+=w*color
        den+=w;observed+=w*sv
    valid=den>1e-8
    accum[valid]/=den[valid,None]
    accum[~valid]=np.median(clean_views["front"]["rgb"][clean_views["front"]["safe"]],axis=0)
    # Seam-aware low-amplitude smoothing only where little skin was observed.
    confidence=np.clip(observed/np.maximum(den,1e-8),0,1)
    for ch in range(3):
        smooth=gaussian_filter(accum[:,:,ch],(6,12),mode=("nearest","wrap"))
        amount=.35*(1-confidence)
        accum[:,:,ch]=(1-amount)*accum[:,:,ch]+amount*smooth
    atlas=E/"skin_corrected_4k.png";Image.fromarray(np.uint8(np.clip(accum,0,255))).save(atlas)
    Image.fromarray(np.uint8(confidence*255)).save(E/"skin_confidence.png")
    old_skin_nodes=[n for n in head.data.materials[0].node_tree.nodes if n.type=="TEX_IMAGE"]
    assert len(old_skin_nodes)==1
    skin_node=old_skin_nodes[0];old_skin_image=skin_node.image
    new_skin_image=bpy.data.images.load(str(atlas.resolve()));new_skin_image.pack();skin_node.image=new_skin_image
    A["skin_reprojection"]={"size":[W,T],"observed_fraction_by_view":{n:v["observed_fraction"] for n,v in clean_views.items()},"uv_high_confidence_fraction":float((confidence>.75).mean()),"source":"original native images; inferred skin shown separately in confidence map","native_detail_not_4k":True,"not_calibrated_albedo":True}
    save()
    # Construct two closed, separately editable meshes, not two copies of
    # the same full head. Both share the nonplanar joint rim and global UV
    # coordinates so skin is continuous across the Assy seam.
    old_head=head;head_material=head.data.materials[0]
    def sample_surface(zval):
        rows=np.asarray(zval)*(H-1);cols=np.broadcast_to(np.arange(N),rows.shape)
        return np.stack([map_coordinates(best[:,:,ax],[rows,cols],order=1,mode="nearest") for ax in (0,1,2)],axis=-1)
    seam=sample_surface(seam_z[None,:])[0]
    # Use equal native grid spacing near the joint, minimizing tangent mismatch.
    neck_levels=48;head_levels=168
    neck_z=np.linspace(0,1,neck_levels)[:,None]*seam_z[None,:]
    head_z=seam_z[None,:]+np.linspace(0,1,head_levels)[:,None]*(1-seam_z[None,:])
    ng=sample_surface(neck_z);hg=sample_surface(head_z)
    ng[-1]=seam;hg[0]=seam
    # Derive common per-vertex surface normals from the original corrected
    # surface; use them on both independent skin shells.
    def make_shell(name,g,uv_z,bottom_cap_z,top_cap_z):
        levels=len(g);vv=g.reshape(-1,3).tolist()
        bot=np.mean(g[0],axis=0);top=np.mean(g[-1],axis=0)
        bot[2]=bottom_cap_z;top[2]=top_cap_z
        vv.extend([bot.tolist(),top.tolist()])
        ff=[];uvs=[]
        for j in range(levels-1):
            for k in range(N):
                kn=(k+1)%N
                ff.append((j*N+k,j*N+kn,(j+1)*N+kn,(j+1)*N+k))
                uvs.append(((k/N,float(uv_z[j,k])),((k+1)/N,float(uv_z[j,kn])),((k+1)/N,float(uv_z[j+1,kn])),(k/N,float(uv_z[j+1,k]))))
        for k in range(N):
            kn=(k+1)%N
            ff.extend([(levels*N,kn,k),(levels*N+1,(levels-1)*N+k,(levels-1)*N+kn)])
            uvs.extend([((k/N,float(uv_z[0,k])),((k+1)/N,float(uv_z[0,kn])),(k/N,float(uv_z[0,k]))),((k/N,float(uv_z[-1,k])),(k/N,float(uv_z[-1,k])),((k+1)/N,float(uv_z[-1,kn])))])
        # Keep surface vertex and face indices stable; cap faces are flat.
        mm=bpy.data.meshes.new(name+"Mesh");mm.from_pydata(vv,[],ff);mm.update()
        ob=bpy.data.objects.new(name,mm);bpy.context.collection.objects.link(ob);mm.materials.append(head_material)
        uv=mm.uv_layers.new(name="Common projected skin UV")
        for i,(poly,coords) in enumerate(zip(mm.polygons,uvs)):
            poly.use_smooth=i<(levels-1)*N
            for li,co in zip(poly.loop_indices,coords):uv.data[li].uv=co
        # Surface custom normals from the same continuous sampling function.
        dz=.001
        zlo=np.maximum(0,uv_z-dz);zhi=np.minimum(1,uv_z+dz)
        along=sample_surface(zhi)-sample_surface(zlo)
        around=np.roll(g,-1,axis=1)-np.roll(g,1,axis=1)
        normal=np.cross(around,along)
        normal/=np.maximum(np.linalg.norm(normal,axis=2,keepdims=True),1e-9)
        normals=normal.reshape(-1,3)
        loop_normals=[]
        for i,poly in enumerate(mm.polygons):
            for li in poly.loop_indices:
                vi=mm.loops[li].vertex_index
                v=normals[vi] if i<(levels-1)*N and vi<len(normals) else tuple(poly.normal)
                loop_normals.append(tuple(v))
        mm.normals_split_custom_set(loop_normals)
        bm=bmesh.new();bm.from_mesh(mm);bad=sum(not ed.is_manifold for ed in bm.edges);bm.free()
        assert bad==0,name+" nonmanifold shell"
        return ob,normal
    # Caps are recessed inside the assembled volume, leaving only the
    # matched skin rims exposed. Head socket booleans require a closed shell.
    neck,nn=make_shell("Character_neck",ng,neck_z,0,float(seam[:,2].mean()-.014))
    newhead,hn=make_shell("Character_head_separate",hg,head_z,float(seam[:,2].mean()+.014),1.0002)
    bpy.data.objects.remove(old_head,do_unlink=True);head=newhead
    # Actual world-coordinate seam measurement, not just target arrays.
    bpy.context.view_layer.update()
    hr=np.array([tuple(head.matrix_world@head.data.vertices[k].co) for k in range(N)])
    nr=np.array([tuple(neck.matrix_world@neck.data.vertices[(neck_levels-1)*N+k].co) for k in range(N)])
    gaps=np.linalg.norm(hr-nr,axis=1)
    # Compare one-sided surface tangents along joint. Cap normals excluded.
    hstep=hg[1]-hg[0];nstep=ng[-1]-ng[-2]
    tt=np.roll(seam,-1,axis=0)-np.roll(seam,1,axis=0)
    ha=np.cross(tt,hstep);na=np.cross(tt,nstep)
    ha/=np.maximum(np.linalg.norm(ha,axis=1,keepdims=True),1e-9)
    na/=np.maximum(np.linalg.norm(na,axis=1,keepdims=True),1e-9)
    angle=np.degrees(np.arccos(np.clip(np.sum(ha*na,axis=1),-1,1)))
    def bbox(ob):
        v=np.array([tuple(ob.matrix_world@p.co) for p in ob.data.vertices])
        return {"min":v.min(axis=0).tolist(),"max":v.max(axis=0).tolist(),"size":np.ptp(v,axis=0).tolist(),"vertices":len(v)}
    A["head_neck_assy"]={"head":bbox(head),"neck":bbox(neck),"independent_meshes":head.data!=neck.data,"seam_points":N,"max_gap":float(gaps.max()),"mean_gap":float(gaps.mean()),"max_tangent_angle_deg":float(angle.max()),"p95_tangent_angle_deg":float(np.percentile(angle,95)),"source_joint_inferred":True,"passed":bool(gaps.max()<=.0005 and np.percentile(angle,95)<=15 and angle.max()<=35),"scope":"sampled external seam and one-sided tangents; not full collision proof"}
    save()
    verts=[v.co.copy() for v in head.data.vertices]; polys=[tuple(f.vertices) for f in head.data.polygons]
    tree=BVHTree.FromPolygons(verts,polys,all_triangles=False)
    def surface(x,z):
        hit=tree.ray_cast(Vector((float(x),-3,float(z))),Vector((0,1,0)),6)[0]
        if hit is None:raise ValueError("head ray missed")
        return float(hit.y)
    def world(px,py):return ((px-cx)/h,1-(py-q["top"])/h)
    skin=head.data.materials[0]
    sclera=material("Sclera",(.77,.72,.68));iris=material("Iris grey green",(.17,.23,.23));pupil=material("Pupil",(.018,.021,.025));limbal=material("Iris rim",(.055,.075,.075))
    scene=bpy.context.scene;cam=scene.camera;scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=95
    def render(a,e,name,zoom=1.24,center=(0,0,.5)):
        aa=math.radians(a);ee=math.radians(e);c=Vector(center)
        cam.location=c+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(c-cam.location).to_track_quat("-Z","Y").to_euler();cam.data.type="ORTHO";cam.data.ortho_scale=zoom
        # Isolate each Workbench render in a fresh Blender process.
        # A native GPU/driver crash must not destroy the assembled model.
        output=(E/name).resolve()
        scene.render.filepath=str(output)
        scene.render.threads_mode="FIXED";scene.render.threads=2
        A["render_in_progress"]=name;save()
        with tempfile.TemporaryDirectory(prefix="p367_render_") as td:
            checkpoint=Path(td)/"view.blend"
            bpy.ops.wm.save_as_mainfile(filepath=str(checkpoint),copy=True,relative_remap=False,compress=True)
            env=os.environ.copy()
            env.update(LIBGL_ALWAYS_SOFTWARE="1",LP_NUM_THREADS="2",OMP_NUM_THREADS="2",MESA_SHADER_CACHE_DISABLE="true")
            attempts=[]
            for attempt in range(1,4):
                if output.exists():output.unlink()
                expr="import bpy; bpy.context.scene.render.filepath="+repr(str(output))+"; bpy.ops.render.render(write_still=True)"
                try:
                    r=subprocess.run([bpy.app.binary_path,"-b",str(checkpoint),"-t","2","--python-exit-code","1","--python-expr",expr],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=90)
                    rc=r.returncode;log=r.stdout.decode("utf-8",errors="replace")
                except subprocess.TimeoutExpired as exc:
                    rc=124;log=str(exc)
                (E/("render_"+Path(name).stem+"_attempt"+str(attempt)+".log")).write_text(log)
                valid=False
                if rc==0 and output.is_file():
                    try:
                        with Image.open(output) as im:im.verify()
                        valid=True
                    except Exception:pass
                attempts.append({"attempt":attempt,"returncode":rc,"valid_image":valid})
                A.setdefault("render_attempts",{})[name]=attempts;save()
                if valid:break
            else:raise RuntimeError("render failed after isolated retries: "+name)
        A["render_in_progress"]=None;save()
    # P369: common dimensional checks are performed on actual mesh coordinates.
    # The source reference uses original pixels and a normalized height of 1.
    A["assy"]={"unit":"normalized crown-to-source-bottom height; native px for traced landmarks","stages":[],"tolerance_relative":.10,"seam_tolerance_normalized":.003,"physical_scale_verified":False}
    assy_items=[]
    def world_vertices(o):
        bpy.context.view_layer.update()
        return np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],dtype=float)
    def measure(o):
        vv=world_vertices(o)
        return {"min":vv.min(axis=0).tolist(),"max":vv.max(axis=0).tolist(),"size":np.ptp(vv,axis=0).tolist(),"bbox_center":((vv.max(axis=0)+vv.min(axis=0))/2).tolist()}
    def assay_stage(o,target,checks):
        current=measure(o)
        record={"part":o.name,"before_assy_target":target,"after_assy_actual":current,"checks":checks,"passed":all(x["passed"] for x in checks.values())}
        A["assy"]["stages"].append(record);save()
        # Save each actual assembly stage including rejected candidates.
        scene.display.shading.color_type="TEXTURE"
        fn="assy_%02d_%s.jpg"%(len(A["assy"]["stages"]),o.name)
        render(0,0,fn)
        assy_items.append((Image.open(E/fn).copy(),o.name+" "+("PASS" if record["passed"] else "FAIL")))
        montage(assy_items,E/"assy_stage_review.jpg",cols=3)
        bpy.ops.wm.save_as_mainfile(filepath=str((E/"assy_latest_checkpoint.blend").resolve()),copy=True,relative_remap=False,compress=True)
        if not record["passed"]:raise RuntimeError("Assy dimension or seam gate failed: "+o.name)
    def check(target,actual,tol):
        err=abs(float(actual)-float(target))
        return {"target":float(target),"actual":float(actual),"absolute_error":err,"tolerance":float(tol),"passed":bool(err<=tol)}
    # Inspect each separate shell and their actual assembled appearance
    # before adding eyes. Separate component files keep the result reusable.
    bpy.ops.object.select_all(action="DESELECT")
    for ob,other,label in ((head,neck,"head_only"),(neck,head,"neck_only")):
        other.hide_render=True;ob.hide_render=False
        bpy.ops.object.select_all(action="DESELECT");ob.select_set(True);bpy.context.view_layer.objects.active=ob
        bpy.ops.export_scene.gltf(filepath=str((E/(label+"_INCOMPLETE.glb")).resolve()),export_format="GLB",use_selection=True)
        scene.display.shading.color_type="SINGLE"
        render(0,0,label+"_front.jpg");render(90,0,label+"_side.jpg")
        other.hide_render=False
    scene.display.shading.color_type="TEXTURE";render(0,0,"head_neck_assy_front.jpg");render(90,0,"head_neck_assy_side.jpg")
    montage([(Image.open(E/f),f) for f in ("head_only_front.jpg","head_only_side.jpg","neck_only_front.jpg","neck_only_side.jpg","head_neck_assy_front.jpg","head_neck_assy_side.jpg")],E/"head_neck_separation_review.jpg",cols=2)
    bpy.ops.object.select_all(action="DESELECT");head.select_set(True);neck.select_set(True);bpy.context.view_layer.objects.active=head
    bpy.ops.wm.save_as_mainfile(filepath=str((E/"head_neck_assy_INCOMPLETE.blend").resolve()),copy=True,relative_remap=False,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((E/"head_neck_assy_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True)
    if not A["head_neck_assy"]["passed"]:raise RuntimeError("head/neck seam gate failed; saved actual separated meshes")
    allparts=[neck];eye_info={};original_count=len(head.data.vertices)
    for side,lm in raw.items():
        xx=np.linspace(lm["upper"][0][0],lm["upper"][-1][0],97)
        up=PchipInterpolator(*np.array(lm["upper"]).T)(xx)
        low=PchipInterpolator(*np.array(lm["lower"]).T)(xx)
        centerx,centerz=world(*lm["iris"]);width=(xx[-1]-xx[0])/h;radius=width*.57
        # Fit globe depth using the entire surrounding orbital skin, not
        # the center ray alone. Positive Y is inward in the front view.
        upper=PchipInterpolator(xx,up);lower=PchipInterpolator(xx,low)
        edge0,edge1=float(xx[0]),float(xx[-1])
        constraints=[]
        for dx in np.linspace(-.995*radius,.995*radius,57):
            for dz in np.linspace(-.995*radius,.995*radius,57):
                rr=dx*dx+dz*dz
                if rr>=radius*radius:continue
                x=centerx+dx;zz=centerz+dz
                px=cx+x*h;py=q["top"]+(1-zz)*h
                # Eye opening is a separate mask; globe must be behind the
                # original skin at all other points. Small margin for raster.
                inside=edge0<=px<=edge1 and float(upper(px))<=py<=float(lower(px))
                if inside:continue
                try:hy=surface(x,zz)
                except ValueError:continue
                constraints.append(hy+math.sqrt(radius*radius-rr)+.0018)
        assert constraints,"no surrounding orbital constraints"
        old_y=surface(centerx,centerz)+radius-.012
        yc=max(old_y,max(constraints))
        A.setdefault("orbital_depth_fit",{})[side]={"old_center_y":old_y,"new_center_y":yc,"inward_shift":yc-old_y,"outside_opening_samples":len(constraints),"max_allowed_outside_protrusion":0.0,"depth_is_inferred":True}
        save()
        # Globe: spherical mesh oriented towards -Y, iris and pupil as regions
        # of actual globe geometry (not separate decals or extra eyeballs).
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,radius=radius,location=(centerx,yc,centerz))
        eye=bpy.context.object;eye.name="Character_eye_"+side;eye.rotation_euler=(math.pi/2,0,0)
        for m in (sclera,iris,pupil,limbal):eye.data.materials.append(m)
        for face in eye.data.polygons:
            face.use_smooth=True
            local=face.center;ang=math.acos(max(-1,min(1,local.z/radius)))
            face.material_index=2 if ang<.14 else 1 if ang<.36 else 3 if ang<.40 else 0
        allparts.append(eye)
        # Aperture cutter uses the traced upper/lower contour; no whole-face cut.
        ring=[world(x,y) for x,y in zip(xx,up)]+[world(x,y) for x,y in zip(xx[-2:0:-1],low[-2:0:-1])]
        M=len(ring);cv=[(x,y,z) for y in (-2,yc+radius+.012) for x,z in ring]
        cf=[tuple(reversed(range(M))),tuple(range(M,2*M))]
        cf.extend((i,(i+1)%M,(i+1)%M+M,i+M) for i in range(M))
        cutter=mesh("temporary socket cutter",cv,cf,[])
        bpy.ops.object.select_all(action="DESELECT");head.select_set(True);bpy.context.view_layer.objects.active=head
        mod=head.modifiers.new("Socket_"+side,"BOOLEAN");mod.operation="DIFFERENCE";mod.solver="EXACT";mod.object=cutter
        before=len(head.data.vertices);bpy.ops.object.modifier_apply(modifier=mod.name);bpy.data.objects.remove(cutter,do_unlink=True)
        assert len(head.data.vertices)!=before,"socket did not change mesh"
        ev=measure(eye);orbital_max=0.
        # Verify measured globe dimensions and center against pre-Assy target.
        eye_checks={axis:check(2*radius,ev["size"][i],.10*2*radius) for i,axis in enumerate(("diameter_x","diameter_y","diameter_z"))}
        for i,axis in enumerate(("center_x","center_y","center_z")):
            eye_checks[axis]=check((centerx,yc,centerz)[i],ev["bbox_center"][i],.002)
        eye_checks["outside_orbit_protrusion"]=check(0,max(0,max(constraints)-.0018-yc),.001)
        assay_stage(eye,{"diameter":2*radius,"center":[centerx,yc,centerz],"source_opening_width":width,"source_opening_height":float(max(low-up)/h),"diameter_basis":"inferred from native opening width; not directly observed"},eye_checks)
        lids=[]
        for label,curve,sign in (("upper",up,1),("lower",low,-1)):
            vv=[];ff=[];uv=[]; clearance=[]
            for k,(px,py) in enumerate(zip(xx,curve)):
                x,z=world(px,py)
                # Taper outer skin bridge near canthi. Inner lid hugs globe.
                taper=max(.15,math.sin(math.pi*k/(len(xx)-1))**.6)
                for j in range(8):
                    s=j/7;zz=z+sign*.022*taper*s
                    rr=(x-centerx)**2+(zz-centerz)**2
                    sy=yc-math.sqrt(max(0,radius**2-rr))-.0015 if rr<radius**2 else yc-.0015
                    hy=surface(x,zz)-.0008
                    # Outer edge must actually meet the head skin. Inner edge
                    # rests on the globe, and intermediate points clear it.
                    # Beyond the globe footprint there is no reason to pull
                    # a lid vertex forward to the globe center plane.
                    if rr>=radius**2:sy=hy
                    blend=s*s*(3-2*s)
                    yy=(1-blend)*sy+blend*hy
                    if rr<radius**2:yy=min(yy,sy)
                    vv.append((float(x),float(yy),float(zz)))
                    uv.append((float((cx+x*h)/(src.width-1)),float(1-(q["top"]+(1-zz)*h)/(src.height-1))))
                    clearance.append(float(np.linalg.norm(np.array([x-centerx,yy-yc,zz-centerz]))-radius))
            for i in range(len(xx)-1):
                for j in range(7):a=i*8+j;ff.append((a,a+8,a+9,a+1))
            # Skin from the original front image, independent upper/lower meshes.
            lm_mat=material("Lid skin "+side+" "+label,(.57,.38,.32))
            ns=lm_mat.node_tree.nodes;nt=ns.new("ShaderNodeTexImage");nt.image=bpy.data.images.load(str(clean_views["front"]["path"].resolve()),check_existing=True);nt.image.pack();ns.active=nt
            lm_mat.node_tree.links.new(nt.outputs["Color"],ns.get("Principled BSDF").inputs["Base Color"])
            lid=mesh("Character_lid_"+side+"_"+label,vv,ff,[lm_mat]);ul=lid.data.uv_layers.new(name="Front source")
            for f in lid.data.polygons:
                for li in f.loop_indices:ul.data[li].uv=uv[lid.data.loops[li].vertex_index]
            lids.append(lid);allparts.append(lid)
            actual=world_vertices(lid)
            # Mesh preserves source vertex order through BMesh conversion;
            # validate by locating nearest actual vertex to each intended rim.
            from scipy.spatial import cKDTree
            kd=cKDTree(actual)
            intended=np.asarray(vv,dtype=float).reshape(len(xx),8,3)
            inner_actual=actual[kd.query(intended[:,0,:])[1]]
            outer_actual=actual[kd.query(intended[:,-1,:])[1]]
            expected_xz=np.array([world(px,py) for px,py in zip(xx,curve)])
            rim_error=np.linalg.norm(inner_actual[:,[0,2]]-expected_xz,axis=1)
            seam=np.array([abs(float(y)-surface(float(x),float(z))) for x,y,z in outer_actual])
            inner_clear=np.linalg.norm(inner_actual-np.array([centerx,yc,centerz]),axis=1)-radius
            checks={"native_lid_rim_max_error":check(0,float(rim_error.max()),.75/h),
                    "outer_skin_seam_max_gap":check(0,float(seam.max()),.003),
                    "sampled_globe_penetration":check(0,max(0,-min(clearance)),.001)}
            assay_stage(lid,{"rim_native_xy":list(zip(xx.tolist(),curve.tolist())),"outer_seam_basis":"original head skin surface","eye_side":side},checks)
            A["parts"].append({"name":lid.name,"vertices":len(vv),"min_sampled_globe_clearance":min(clearance),"closed_solid":False,"surface_patch":True})
        A["parts"].append({"name":eye.name,"vertices":len(eye.data.vertices),"radius":radius,"center":[centerx,yc,centerz]})
        eye_info[side]={"source_width":width,"source_height":float(max(low-up)/h),"center":[centerx,yc,centerz],"radius":radius}
        save()
        # Keep the actual partial model even if the next image cannot render.
        bpy.ops.wm.save_as_mainfile(filepath=str((E/("eye_"+side+"_checkpoint.blend")).resolve()),copy=True,relative_remap=False,compress=True)
        scene.display.shading.color_type="TEXTURE";render(0,0,"eye_"+side+"_stage.jpg",.30,(centerx,yc,centerz))
    A["eye_measurements"]=eye_info;A["head_vertices_before_socket"]=original_count;A["head_vertices_after_socket"]=len(head.data.vertices)
    bpy.ops.object.select_all(action="DESELECT")
    for o in [head]+allparts:o.select_set(True)
    bpy.context.view_layer.objects.active=head
    bpy.ops.wm.save_as_mainfile(filepath=str((E/"head_with_eyes_INCOMPLETE.blend").resolve()),copy=True,relative_remap=False,compress=True)
    bpy.ops.export_scene.gltf(filepath=str((E/"head_with_eyes_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True)
    A["assembly_checkpoint_saved"]=True;save()
    # Same eight-direction review as previous batch.
    directions=[("front",0,0),("left45",45,0),("left90",90,0),("back",180,0),("right90",270,0),("right45",315,0),("top",0,89),("bottom",0,-89)]
    for kind in ("clay","texture"):
        scene.display.shading.color_type="SINGLE" if kind=="clay" else "TEXTURE"
        scene.display.shading.single_color=(.65,.50,.42)
        items=[]
        for n,a,e in directions:
            file=kind+"_"+n+".jpg";render(a,e,file);items.append((Image.open(E/file),n))
        montage(items,E/("head_with_eyes_"+kind+"_review.jpg"))
    # Actual front rendering: assign white to globes, black to head/lids.
    # Mask visible eye opening (occlusion included), not projected vertices.
    mats={o.name:list(o.data.materials) for o in [head]+allparts}
    black=material("diagnostic black",(0,0,0));white=material("diagnostic white",(1,1,1))
    for o in [head]+allparts:
        for i in range(len(o.data.materials)):o.data.materials[i]=white if o.name.startswith("Character_eye_") else black
    scene.display.shading.light="FLAT";scene.display.shading.color_type="MATERIAL";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.world.color=(0,0,0)
    scene.render.image_settings.file_format="PNG";render(0,0,"visible_eye_mask.png")
    gm=np.asarray(Image.open(E/"visible_eye_mask.png").convert("RGB")).max(axis=2)>127
    S=512;k=1.24*h/S;transform=(k,0,cx-k*S/2,0,k,q["top"]+h/2-k*S/2)
    registered=src.transform((S,S),Image.Transform.AFFINE,transform,Image.Resampling.BICUBIC)
    rawmask=Image.new("L",src.size);d=ImageDraw.Draw(rawmask)
    for lm in raw.values():d.polygon(lm["upper"]+list(reversed(lm["lower"])),fill=255)
    rm_native=np.asarray(rawmask.transform((S,S),Image.Transform.AFFINE,transform,Image.Resampling.NEAREST))>127
    # Evaluate the continuous traced aperture on the render pixel grid.
    # Also retain original nearest-pixel metric for comparison to P367.
    precise=Image.new("L",(S*4,S*4));draw=ImageDraw.Draw(precise)
    for lm in raw.values():
        ax=np.linspace(lm["upper"][0][0],lm["upper"][-1][0],193)
        au=PchipInterpolator(*np.array(lm["upper"]).T)(ax)
        al=PchipInterpolator(*np.array(lm["lower"]).T)(ax)
        def pp(px,py):return ((px-transform[2])/k*4,(py-transform[5])/k*4)
        draw.polygon([pp(x,y) for x,y in zip(ax,au)]+[pp(x,y) for x,y in zip(ax[::-1],al[::-1])],fill=255)
    rm=np.asarray(precise.resize((S,S),Image.Resampling.LANCZOS))>127
    rgb=np.asarray(registered).copy();rgb[rm&~gm]=[255,70,70];rgb[gm&~rm]=[60,160,255];rgb[rm&gm]=[60,220,140]
    over=Image.fromarray(rgb);over.save(E/"eye_parts_overlay_review.jpg",quality=95)
    measurements={}
    for side,sl in (("L",slice(0,256)),("R",slice(256,512))):
        r=rm[:,sl];g=gm[:,sl];yy,xx=np.where(g);ry,rx=np.where(r)
        iou=float((r&g).sum()/max(1,(r|g).sum()))
        def ext(x):return int(x.max()-x.min()+1) if len(x) else 0
        rn=rm_native[:,sl]
        native_iou=float((rn&g).sum()/max(1,(rn|g).sum()))
        measurements[side]={"native_raster_iou_p367_comparison":native_iou,"visible_eye_iou":iou,"width_error":abs(ext(xx)-ext(rx))/max(1,ext(rx)),"height_error":abs(ext(yy)-ext(ry))/max(1,ext(ry)),"center_error_render_px":float(math.hypot(xx.mean()-rx.mean(),yy.mean()-ry.mean())) if len(xx) and len(rx) else None}
    for o in [head]+allparts:
        for i,m in enumerate(mats[o.name]):o.data.materials[i]=m
    scene.render.image_settings.file_format="JPEG";scene.display.shading.light="STUDIO";scene.display.shading.color_type="TEXTURE"
    scene.world.color=(.1,.1,.1);scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
    items=[]
    for side,info in eye_info.items():
        for a in (0,35 if side=="R" else -35):
            file="fit_"+side+"_"+str(a)+".jpg";render(a,0,file,.30,tuple(info["center"]));items.append((Image.open(E/file),side+" "+str(a)))
    montage(items,E/"eyelid_fit_review.jpg")
    chart=Image.new("RGB",(900,190),(32,32,35));dr=ImageDraw.Draw(chart);dr.text((10,10),"P374 actual visible-eye mask vs native trace",fill="white")
    for i,(s,m) in enumerate(measurements.items()):dr.text((10,45+i*40),"%s IoU %.1f%%  width error %.1f%%  height error %.1f%%"%(s,100*m["visible_eye_iou"],100*m["width_error"],100*m["height_error"]),fill="white")
    chart.save(E/"eye_dimension_review.jpg",quality=95)
    # Measure spacing and center from actual rendered aperture masks.
    def region_center(mask,sl,offset):
        yy,xx=np.where(mask[:,sl])
        return np.array([xx.mean()+offset,yy.mean()]) if len(xx) else None
    ref_centers=[region_center(rm,s,o) for s,o in ((slice(0,256),0),(slice(256,512),256))]
    mod_centers=[region_center(gm,s,o) for s,o in ((slice(0,256),0),(slice(256,512),256))]
    refdist=float(np.linalg.norm(ref_centers[1]-ref_centers[0])) if all(v is not None for v in ref_centers) else 0.
    mdist=float(np.linalg.norm(mod_centers[1]-mod_centers[0])) if all(v is not None for v in mod_centers) else 0.
    A["assy"]["eye_spacing"]=check(refdist,mdist,.10*refdist)
    A["assy"]["eye_center_checks"]={side:check(0,m["center_error_render_px"] if m["center_error_render_px"] is not None else 512,2.5) for side,m in measurements.items()}
    # Actual assembled head silhouette, across all five observed directions.
    # Unlike the pre-Assy P365 gate, this re-renders the seven-object model.
    saved_mats={o.name:list(o.data.materials) for o in [head]+allparts}
    for o in [head]+allparts:
        for i in range(len(o.data.materials)):o.data.materials[i]=white
    scene.display.shading.light="FLAT";scene.display.shading.color_type="MATERIAL";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.world.color=(0,0,0)
    scene.render.image_settings.file_format="PNG"
    srcdims=json.loads((O/"source_dimensions.json").read_text())["views"]
    head_metrics={};head_items=[]
    for n,a in (("front",0),("left45",45),("left90",90),("back",180),("right90",270)):
        sq=p["prepare"](Image.open(native/("bald_"+n+".png")),"bald")
        sh=sq["bottom"]-sq["top"];scx=float(np.median(sq["center"][145:365]));sk=1.24*sh/512
        st=(sk,0,scx-sk*256,0,sk,sq["top"]+sh/2-sk*256)
        sm=np.asarray(Image.open(O/"part_masks"/(n+"_base_shape.png")).convert("L").transform((512,512),Image.Transform.AFFINE,st,Image.Resampling.NEAREST))>127
        filename="assy_head_mask_"+n+".png";render(a,0,filename)
        mm=np.asarray(Image.open(E/filename).convert("RGB")).max(axis=2)>127
        iou=float((sm&mm).sum()/max(1,(sm|mm).sum()))
        dims={}
        for label,dim in srcdims[n]["stations"].items():
            row=int(np.clip(round(256+(.5-dim["z"])*512/1.24),0,511))
            def width_at(mask):
                ids=np.flatnonzero(mask[row])
                return float((ids[-1]-ids[0]+1)*1.24/512) if len(ids) else 0.
            target=width_at(sm);dims[label]=check(target,width_at(mm),.10*target)
        local_jaw={}
        zz=1-(st[5]+np.arange(512)*sk-sq["top"])/sh
        for label,(za,zb) in lower_regions.items():
            band=((zz>=za)&(zz<=zb))[:,None]
            r=sm&band;g=mm&band
            value=float((r&g).sum()/max(1,(r|g).sum()))
            local_jaw[label]={"iou":value,"passed":value>=.90}
        head_metrics[n]={"iou":iou,"dimensions":dims,"jaw_regions":local_jaw,"passed":iou>=.90 and all(v["passed"] for v in dims.values()) and all(v["passed"] for v in local_jaw.values())}
        overlay=np.zeros((512,512,3),np.uint8);overlay[sm&mm]=[180,180,180];overlay[sm&~mm]=[255,70,70];overlay[mm&~sm]=[60,160,255]
        head_items.append((Image.fromarray(overlay),n+" "+str(round(iou*100,1))+"%"))
    montage(head_items,E/"assy_head_overlay_review.jpg",cols=3)
    A["assy"]["assembled_head"]=head_metrics
    A["assy"]["passed"]=all(s["passed"] for s in A["assy"]["stages"]) and len(A["assy"]["stages"])==6 and A["assy"]["eye_spacing"]["passed"] and all(v["passed"] for v in A["assy"]["eye_center_checks"].values()) and all(v["passed"] for v in head_metrics.values())
    chart=Image.new("RGB",(1200,100+len(A["assy"]["stages"])*65+len(head_metrics)*42),(32,32,35));dd=ImageDraw.Draw(chart);dd.text((12,12),"P374 ASSEMBLY DIMENSION AND JOINT CHECKS",fill="white");yy=45
    for stage in A["assy"]["stages"]:
        dd.text((12,yy),stage["part"]+" : "+("PASS" if stage["passed"] else "FAIL"),fill="white");yy+=18
        dd.text((12,yy),"  ".join(k+"="+str(round(v["absolute_error"],5)) for k,v in stage["checks"].items()),fill="white");yy+=47
    for n,v in head_metrics.items():
        dd.text((12,yy),n+" assembled IoU %.2f%% ; stations %d/%d"%(100*v["iou"],sum(x["passed"] for x in v["dimensions"].values()),len(v["dimensions"])),fill="white");yy+=42
    dd.text((12,yy),"Eye spacing error: %.3f render px"%A["assy"]["eye_spacing"]["absolute_error"],fill="white")
    chart.save(E/"assy_dimension_comparison.jpg",quality=95)
    for o in [head]+allparts:
        for i,m in enumerate(saved_mats[o.name]):o.data.materials[i]=m
    scene.render.image_settings.file_format="JPEG";scene.display.shading.light="STUDIO";scene.display.shading.color_type="TEXTURE";scene.world.color=(.1,.1,.1);scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
    save()
    # Measure local appearance using actual flat-lit renders of the same
    # assembled geometry before/after texture correction. These are
    # diagnostic RGB errors, not a claim of photorealism or a calibrated albedo.
    skin_node.image=new_skin_image
    lid_nodes=[n for o in allparts if o.name.startswith("Character_lid_") for n in o.data.materials[0].node_tree.nodes if n.type=="TEX_IMAGE"]
    clean_lid_images=[n.image for n in lid_nodes]
    raw_lid=bpy.data.images.load(str((native/"bald_front.png").resolve()),check_existing=True);raw_lid.pack()
    scene.display.shading.color_type="TEXTURE";scene.display.shading.light="FLAT";scene.display.shading.show_shadows=False;scene.display.shading.show_cavity=False;scene.world.color=(.1,.1,.1)
    scene.render.image_settings.file_format="PNG"
    appearance={};review_items=[]
    for n,v in viewdata.items():
        sq=v["q"];sh=v["h"];scx=v["cx"];sk=1.24*sh/512
        tr=(sk,0,scx-sk*256,0,sk,sq["top"]+sh/2-sk*256)
        rawref=Image.fromarray(sq["rgb"]).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.BICUBIC)
        target=Image.fromarray(clean_views[n]["rgb"].astype(np.uint8)).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.BICUBIC)
        safe=np.asarray(Image.fromarray(clean_views[n]["safe"].astype(np.uint8)*255).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.NEAREST))>127
        mm=np.asarray(Image.open(E/("assy_head_mask_"+n+".png")).convert("RGB")).max(axis=2)>127
        safe &= binary_erosion(mm,iterations=2)
        assert safe.sum()>100
        skin_node.image=old_skin_image
        for node in lid_nodes:node.image=raw_lid
        render(v["a"],0,"skin_before_"+n+".png")
        skin_node.image=new_skin_image
        for node,im in zip(lid_nodes,clean_lid_images):node.image=im
        render(v["a"],0,"skin_after_"+n+".png")
        old=Image.open(E/("skin_before_"+n+".png")).convert("RGB");new=Image.open(E/("skin_after_"+n+".png")).convert("RGB")
        targetarr=np.asarray(rawref,dtype=np.float32)
        be=np.abs(np.asarray(old,dtype=np.float32)-targetarr).mean(axis=2)/255
        ae=np.abs(np.asarray(new,dtype=np.float32)-targetarr).mean(axis=2)/255
        y,x=np.mgrid[0:512,0:512];z=1-(tr[5]+y*sk-sq["top"])/sh
        zones={"crown":z>.75,"forehead":(z>.60)&(z<=.75),"midface":(z>.37)&(z<=.60),"jaw_neck":z<=.37}
        local={}
        for label,mask in zones.items():
            m=safe&mask
            if m.sum()>50:local[label]={"pixels":int(m.sum()),"before_mae":float(be[m].mean()),"after_mae":float(ae[m].mean())}
        appearance[n]={"observed_skin_pixels":int(safe.sum()),"before_mae":float(be[safe].mean()),"after_mae":float(ae[safe].mean()),"regions":local}
        heat=np.zeros((512,512,3),np.uint8);heat[safe,0]=np.uint8(np.clip(ae[safe]*510,0,255));heat[safe,1]=np.uint8(np.clip((be[safe]-ae[safe])*510,0,255))
        overlay=Image.blend(rawref,new,.5)
        review_items.extend([(rawref,n+" original"),(old,n+" previous UV / same geometry"),(new,n+" corrected UV"),(overlay,n+" 50% overlay"),(Image.fromarray(heat),n+" observed error red / improvement green")])
        save()
    montage(review_items,E/"skin_appearance_overlay_review.jpg",cols=5,cell=384)
    before=float(np.mean([v["before_mae"] for v in appearance.values()]));after=float(np.mean([v["after_mae"] for v in appearance.values()]))
    A["appearance_regression"]={"views":appearance,"mean_before_mae":before,"mean_after_mae":after,"improved":bool(after<before),"per_view_nonregression":bool(all(v["after_mae"]<=v["before_mae"]+.015 for v in appearance.values())),"same_geometry_for_texture_ab_test":True,"not_anatomical_approval":True}
    scene.render.image_settings.file_format="JPEG";scene.display.shading.light="STUDIO";scene.display.shading.color_type="TEXTURE";scene.world.color=(.1,.1,.1);scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
    save()
    # Jaw review is based on actual rendered mesh and source, not the UV proxy.
    jaw_items=[]
    for n,v in viewdata.items():
        sq=v["q"];sh=v["h"];scx=v["cx"];sk=1.24*sh/512
        tr=(sk,0,scx-sk*256,0,sk,sq["top"]+sh/2-sk*256)
        ref=Image.fromarray(sq["rgb"]).transform((512,512),Image.Transform.AFFINE,tr,Image.Resampling.BICUBIC)
        j0=int(256+(.5-.45)*512/1.24);j1=int(256+(.5-.05)*512/1.24)
        bounds=(75,j0,437,j1)
        jaw_items.extend([(ref.crop(bounds),n+" original lower face"),(Image.open(E/("clay_"+n+".jpg")).crop(bounds),n+" mesh"),(Image.open(E/("texture_"+n+".jpg")).crop(bounds),n+" projected skin")])
    montage(jaw_items,E/"jaw_neck_source_mesh_review.jpg",cols=3,cell=400)
    # Re-measure the actual seam after all eye socket booleans.
    # Find matching points in the resulting head, since boolean can reorder vertices.
    from scipy.spatial import cKDTree
    actual_head=world_vertices(head);actual_neck=world_vertices(neck)
    kd=cKDTree(actual_head);d,idx=kd.query(nr)
    A["head_neck_assy"]["post_eye_assy_max_gap"]=float(d.max())
    A["head_neck_assy"]["passed"]=bool(A["head_neck_assy"]["passed"] and d.max()<=.0005)
    A["actual_visible_eye_test"]=measurements;A["eye_gate"]=all(m["visible_eye_iou"]>=.90 and m["width_error"]<=.10 and m["height_error"]<=.10 for m in measurements.values())
    A["limitations"]=["Automatic contrast-based eye estimates from template cells; not independently verified","Globe depth and radius inferred","Lid surface clearance is sampled vertices only, not full collision certification","Back/top/bottom lack references","No blink or face anatomy approval"]
    bpy.ops.object.select_all(action="DESELECT")
    for o in [head]+allparts:o.select_set(True)
    bpy.context.view_layer.objects.active=head
    bpy.ops.wm.save_as_mainfile(filepath=str((E/"head_with_eyes_INCOMPLETE.blend").resolve()),compress=True)
    bpy.ops.export_scene.gltf(filepath=str((E/"head_with_eyes_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True)
    A["status"]="review_only";save()
try:main()
except Exception as e:
    A["error"]=str(e);save();traceback.print_exc();raise
