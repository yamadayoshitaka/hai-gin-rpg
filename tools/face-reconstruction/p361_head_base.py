"""P361: isolated scalp/face base surface experiment. Run only in Blender.
No donor head, no external image generation, no facial/hair objects.
P360 texture is a provisional color preview, never a validated UV reconstruction.
"""
import bpy, math, json, time, traceback, runpy
from pathlib import Path
from mathutils import Vector
from PIL import Image, ImageDraw, ImageOps
import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d

O=Path("work/p361"); O.mkdir(parents=True,exist_ok=True)
A={"revision":"P365","stage":"head_base_only","status":"failure","releaseApproved":False,"quality_pass":False,"mesh_generated":False,"image_generation_api_calls":0}
start=time.monotonic()
def save(): (O/"audit.json").write_text(json.dumps(A,indent=2))
def main():
    # Reuse the existing input processing, but make only one 3D object.
    p=runpy.run_path("tools/face-reconstruction/p360_image_strip.py")
    src=Path("work/p360"); angles=p["ANGLES"]
    data={n:p["prepare"](Image.open(src/"native"/("bald_"+n+".png")),"bald") for n in angles}
    H,N=192,384
    z=np.linspace(0,1,H); t=np.arange(N)*2*np.pi/N
    xy=np.stack([np.sin(t),-np.cos(t)],axis=-1)
    # P363: independent source-space regions, manually anchored to this fixed
    # Lucia sheet. These are approximate review masks, not verified landmarks.
    # Each tuple is a normalized bounding rectangle on the NATIVE crop.
    boxes={
      "front":{"ear_L":(.15,.41,.29,.65),"ear_R":(.72,.41,.84,.65),"nose":(.43,.40,.58,.63),"eye_L":(.28,.38,.45,.51),"eye_R":(.55,.38,.73,.51),"lips":(.38,.65,.63,.75)},
      "left45":{"ear_R":(.68,.40,.84,.64),"nose":(.06,.42,.32,.65),"eye_L":(.07,.37,.20,.50),"eye_R":(.22,.37,.45,.51),"lips":(.12,.65,.40,.75)},
      "left90":{"ear_R":(.49,.41,.69,.65),"nose":(.00,.40,.23,.62),"eye_R":(.03,.37,.22,.50),"lips":(.03,.63,.25,.73)},
      "back":{"ear_L":(.07,.40,.21,.66),"ear_R":(.81,.40,.98,.66)},
      "right90":{"ear_L":(.32,.41,.52,.65),"nose":(.78,.40,1.,.62),"eye_L":(.78,.37,.96,.50),"lips":(.77,.63,.98,.73)}
    }
    # Manually traced ear outlines from the actual native source sheet.
    # Names describe image side in front/back and visible side in profile.
    ear_polys={
      "front":{"ear_L":[(.24,.40),(.20,.39),(.17,.41),(.16,.46),(.18,.53),(.21,.58),(.25,.58),(.27,.54),(.25,.47)],"ear_R":[(.84,.40),(.88,.39),(.91,.41),(.90,.48),(.87,.55),(.84,.58),(.81,.57),(.81,.50)]},
      "left45":{"ear_R":[(.76,.39),(.82,.39),(.86,.43),(.86,.48),(.83,.54),(.78,.58),(.74,.56),(.73,.48),(.74,.43)]},
      "left90":{"ear_R":[(.53,.39),(.59,.38),(.64,.41),(.65,.45),(.63,.51),(.59,.56),(.54,.58),(.49,.56),(.49,.51),(.51,.45)]},
      "back":{"ear_L":[(.13,.40),(.10,.39),(.08,.41),(.09,.48),(.12,.55),(.16,.58),(.19,.57),(.18,.50)],"ear_R":[(.90,.39),(.94,.39),(.96,.42),(.95,.49),(.92,.55),(.88,.58),(.85,.57),(.86,.49)]},
      "right90":{"ear_L":[(.37,.39),(.42,.38),(.47,.41),(.49,.46),(.49,.52),(.46,.56),(.41,.58),(.36,.55),(.34,.50),(.34,.44)]}
    }
    from scipy.interpolate import PchipInterpolator
    from scipy.ndimage import binary_fill_holes
    masks_dir=O/"part_masks";masks_dir.mkdir(exist_ok=True)
    source_items=[];region_audit={}
    for n in angles:
        q=data[n];rgb=q["rgb"];h0,w0=rgb.shape[:2]
        labels=np.zeros((h0,w0),np.uint8); parts={}
        # Fixed precedence yields disjoint regions; retain the original pixels.
        for i,(part,b) in enumerate(boxes[n].items(),1):
            x0,y0,x1,y1=b
            if part in ear_polys[n]:
                canvas=Image.new("L",(w0,h0));ImageDraw.Draw(canvas).polygon([(round(x*(w0-1)),round(y*(h0-1))) for x,y in ear_polys[n][part]],fill=255)
                m=np.asarray(canvas)>0
            else:
                m=np.zeros((h0,w0),bool);m[round(y0*h0):round(y1*h0),round(x0*w0):round(x1*w0)]=True
            m &= q["mask"] & (labels==0);labels[m]=i;parts[part]=int(m.sum())
            Image.fromarray(m.astype(np.uint8)*255).save(masks_dir/(n+"_"+part+".png"))
        skin=q["mask"]&(labels==0)
        Image.fromarray(skin.astype(np.uint8)*255).save(masks_dir/(n+"_head_skin.png"))
        q["skin_only"]=skin
        # Reconstruct a smooth underlying skull contour rather than leaving
        # rectangular gaps. Use source jaw/neck unchanged outside ear band.
        raw=q["mask"];rows=np.arange(h0);lo=np.full(h0,np.nan);hi=lo.copy()
        for j in rows:
            xs=np.flatnonzero(raw[j])
            if len(xs):lo[j]=xs[0];hi[j]=xs[-1]
        good=np.isfinite(lo)
        L=np.interp(rows,rows[good],lo[good]);U=np.interp(rows,rows[good],hi[good])
        def replace_edge(v,y0,y1):
            j0=int(y0*h0);j1=int(y1*h0)
            anchors=np.r_[np.arange(max(0,j0-9),j0+1),np.arange(j1,min(h0,j1+10))]
            smooth=PchipInterpolator(anchors,v[anchors])(rows[j0:j1+1])
            blend=np.sin(np.linspace(0,np.pi,j1-j0+1))**.35
            out=v.copy();out[j0:j1+1]=v[j0:j1+1]*(1-blend)+smooth*blend
            return out
        if n in ("front","back"):
            L=replace_edge(L,.365,.625);U=replace_edge(U,.365,.625)
        if n=="left90":L=replace_edge(L,.435,.625)
        if n=="right90":U=replace_edge(U,.435,.625)
        # Left oblique nose is kept as a diagnostic uncertainty, not a cut box.
        # Jaw is an anatomical subregion of head skin; preserve its contour.
        L=gaussian_filter1d(L,.8);U=gaussian_filter1d(U,.8)
        shape=(np.arange(w0)[None,:]>=L[:,None])&(np.arange(w0)[None,:]<=U[:,None])&good[:,None]
        shape=binary_fill_holes(shape)
        # Keep a separate jaw target region for local scoring.
        jaw=shape&(rows[:,None]>=round(.60*h0))&(rows[:,None]<=round(.80*h0))
        Image.fromarray(jaw.astype(np.uint8)*255).save(masks_dir/(n+"_jaw_target.png"))
        q["base_shape"]=shape
        q["jaw_target"]=jaw
        Image.fromarray(shape.astype(np.uint8)*255).save(masks_dir/(n+"_base_shape.png"))
        palette=np.array([[0,0,0],[255,95,70],[65,160,255],[220,180,55],[180,90,230],[45,200,130],[245,125,200]],np.uint8)
        vis=rgb.copy()
        for i in range(1,len(boxes[n])+1):
            m=labels==i;vis[m]=(.45*rgb[m]+.55*palette[i]).astype(np.uint8)
        source_items.extend([(Image.fromarray(rgb),n+" raw"),(Image.fromarray(vis),n+" separated regions"),(Image.fromarray(shape.astype(np.uint8)*255),n+" base target")])
        region_audit[n]={"part_pixels":parts,"skin_pixels":int(skin.sum()),"partition_complete":bool((skin.sum()+sum(parts.values()))==q["mask"].sum()),"manual_approximate_masks":True,"ear_polygon_traced":True,"jaw_target_pixels":int(jaw.sum())}
    p["montage"](source_items,O/"source_part_separation.jpg",cols=3,cell=384)
    A["source_parts"]={"views":region_audit,"right45":"excluded: duplicate-facing oblique","hair":"deferred separate object","eyelid_brow_lash_mouth_internals":"deferred independent detailed segmentation"}
    save()
    # P362: decouple skull width from ear protrusions. The center of every
    # cross section moves independently (especially chin/neck in side views).
    from scipy.ndimage import median_filter, map_coordinates
    from scipy.interpolate import PchipInterpolator
    targets=[]; views=[]
    for n,a in angles.items():
        q=data[n];h=q["bottom"]-q["top"]
        cx=float(np.median(q["center"][145:365]))
        l=np.interp(1-z,np.linspace(0,1,1024),(q["center"]-q["radius"]-cx)/h)
        r=np.interp(1-z,np.linspace(0,1,1024),(q["center"]+q["radius"]-cx)/h)
        l=gaussian_filter1d(l,2);r=gaussian_filter1d(r,2)
        d=np.array([math.cos(math.radians(a)),math.sin(math.radians(a))])
        views.append((n,a,d,l.copy(),r.copy(),q,cx,h))
        # Front/back ear zone is excluded from skull targets. Estimate the
        # continuous skin contour between just below and above ear attachments.
        if n in ("front","back"):
            c=(r+l)/2;w=(r-l)/2
            j0=int(.40*(H-1));j1=int(.65*(H-1))
            j2=int(.70*(H-1))
            anchors=np.r_[np.arange(0,j0),np.arange(j2,H)]
            baseline=PchipInterpolator(z[anchors],w[anchors])(z)
            mix=np.clip((z-.38)/.05,0,1)*np.clip((.72-z)/.05,0,1)
            w=w-mix*np.maximum(0,w-baseline)
            l=c-w;r=c+w
        targets.extend([(d,r,n),(-d,-l,n)])
    # Start from FRONT ONLY. Add each camera to the model once in angular
    # order and retain all preceding camera constraints during optimization.
    # Build profile targets directly from separated masks.
    order=("front","left45","left90","back","right90")
    target_views={}
    for n,a,d,l,r,q,cx,h in views:
        lo=[];hi=[]
        for zz in z:
            row=int(np.clip(round(q["top"]+h*(1-zz)),0,q["rgb"].shape[0]-1))
            xs=np.flatnonzero(q["base_shape"][row])
            lo.append((xs[0]-cx)/h if len(xs) else np.nan)
            hi.append((xs[-1]-cx)/h if len(xs) else np.nan)
        lo=np.array(lo);hi=np.array(hi);valid=np.isfinite(lo)&np.isfinite(hi)
        assert valid.sum()>.7*H,n+" insufficient base mask"
        lo=gaussian_filter1d(np.interp(z,z[valid],lo[valid]),2.5)
        hi=gaussian_filter1d(np.interp(z,z[valid],hi[valid]),2.5)
        target_views[n]=(d,lo,hi)
    # P365: derive dimensional constraints from the original native pixels.
    # All values are ratios of the observed crown-to-crop-bottom length;
    # no metric scale, invented centimetres, or 4K pseudo-precision.
    stations={"cranial_width":.82,"temple_width":.68,"cheek_width":.52,"jaw_width":.30,"chin_neck_width":.20,"neck_width":.10}
    source_dims={};measure_items=[]
    for n,a,d,l,r,q,cx,h in views:
        im=Image.fromarray(q["rgb"]).resize((q["rgb"].shape[1]*4,q["rgb"].shape[0]*4),Image.Resampling.NEAREST)
        draw=ImageDraw.Draw(im);rows={}
        for label,zz in stations.items():
            j=int(np.clip(round(q["top"]+h*(1-zz)),0,q["rgb"].shape[0]-1))
            raw=np.flatnonzero(q["mask"][j]);base=np.flatnonzero(q["base_shape"][j])
            if not len(raw) or not len(base):continue
            x0,x1=int(base[0]),int(base[-1]);w=x1-x0+1
            rows[label]={"native_row":j,"raw_width_px":int(raw[-1]-raw[0]+1),"base_width_px":w,"base_width_ratio":w/h,"center_ratio":((x0+x1)/2-cx)/h,"z":zz}
            draw.line((x0*4,j*4,x1*4,j*4),fill=(80,255,190),width=2)
            draw.text((max(0,x0*4),max(0,j*4-13)),label.split("_")[0]+" "+str(w)+"px",fill="white",stroke_width=1,stroke_fill="black")
        parts={}
        for part in boxes[n]:
            m=np.asarray(Image.open(masks_dir/(n+"_"+part+".png")))>0
            yy,xx=np.where(m)
            if not len(xx):continue
            parts[part]={"native_bbox_px":[int(xx.min()),int(yy.min()),int(xx.max()),int(yy.max())],"width_px":int(xx.max()-xx.min()+1),"height_px":int(yy.max()-yy.min()+1),"width_ratio":float((xx.max()-xx.min()+1)/h),"height_ratio":float((yy.max()-yy.min()+1)/h),"center_x_ratio":float(((xx.min()+xx.max())/2-cx)/h),"center_z_ratio":float(1-((yy.min()+yy.max())/2-q["top"])/h),"measurement_basis":"approximate separated source mask"}
            if part.startswith("ear"):
                draw.rectangle((int(xx.min())*4,int(yy.min())*4,int(xx.max())*4,int(yy.max())*4),outline=(255,190,60),width=2)
        if n in ("left90","right90"):
            # Difference of raw silhouette and ear/nose-separated base in
            # the nose band estimates protrusion, not a calibrated 3D depth.
            gaps=[]
            for j in range(round(.435*q["rgb"].shape[0]),round(.625*q["rgb"].shape[0])):
                raw=np.flatnonzero(q["mask"][j]);base=np.flatnonzero(q["base_shape"][j])
                if len(raw) and len(base):
                    gaps.append((int(base[0]-raw[0]) if n=="left90" else int(raw[-1]-base[-1]),j))
            if gaps:
                gap,j=max(gaps);parts["nose_profile_projection"]={"native_px":max(0,gap),"ratio":max(0,gap)/h,"row":j,"measurement_basis":"raw edge minus interpolated base; approximate"}
        source_dims[n]={"native_size":list(q["rgb"].shape[:2][::-1]),"reference_height_px":int(h),"stations":rows,"parts":parts}
        measure_items.append((im,n+" native measurement"))
    p["montage"](measure_items,O/"source_dimension_review.jpg",cols=3,cell=480)
    A["source_dimensions"]={"views":source_dims,"unit":"native px and normalized ratio","physical_scale_verified":False,"limitations":"station positions and part masks approximate; source views not calibrated cameras"}
    (O/"source_dimensions.json").write_text(json.dumps(A["source_dimensions"],indent=2))
    save()
    d,l,r=target_views["front"]
    rx=np.maximum(.002,(r-l)/2);ry=rx*1.02
    C=np.stack([(l+r)/2,np.zeros(H)],axis=1)
    R=1/np.sqrt((xy[None,:,0]/rx[:,None])**2+(xy[None,:,1]/ry[:,None])**2)
    history=[];active=[];accepted=[]
    def projected(rad,cent,d):
        return rad*(xy@d)[None,:]+(cent@d)[:,None]
    def metrics(rad,cent,n):
        d,l,r=target_views[n];pp=projected(rad,cent,d);lo=pp.min(axis=1);hi=pp.max(axis=1)
        inter=np.maximum(0,np.minimum(r,hi)-np.maximum(l,lo)).sum()
        union=(np.maximum(r,hi)-np.minimum(l,lo)).sum()
        return float(inter/max(union,1e-9))
    def loss(rad,cent,names):
        vals=[]
        for n in names:
            d,l,r=target_views[n];pp=projected(rad,cent,d)
            region=1+1.8*np.exp(-((z-.28)/.12)**2)+.7*np.exp(-((z-.50)/.10)**2)
            base_loss=np.mean(region*((pp.min(axis=1)-l)**2+(pp.max(axis=1)-r)**2))
            dimloss=[]
            for name,dim in source_dims[n]["stations"].items():
                j=int(round(dim["z"]*(H-1)))
                width=pp[j].max()-pp[j].min()
                # Native silhouette edge-to-edge distance, not inclusive pixel count.
                target=(dim["base_width_px"]-1)/source_dims[n]["reference_height_px"]
                dimloss.append((width-target)**2)
            vals.append(base_loss+.35*np.mean(dimloss) if dimloss else base_loss)
        return float(np.mean(vals)+.4*np.mean((rad-np.roll(rad,1,axis=1))**2))
    def review(rad,cent,names,filename):
        ims=[]
        for n in names:
            d,l,r=target_views[n];pp=projected(rad,cent,d);lo=pp.min(axis=1);hi=pp.max(axis=1)
            im=Image.new("RGB",(512,512),(35,35,38));dr=ImageDraw.Draw(im)
            def curve(x):return [(float(256+410*v),float(461-410*k)) for v,k in zip(x,z)]
            dr.line(curve(l),fill=(255,190,50),width=3);dr.line(curve(r),fill=(255,190,50),width=3)
            dr.line(curve(lo),fill=(50,230,220),width=2);dr.line(curve(hi),fill=(50,230,220),width=2)
            dr.text((12,10),"base contour %.1f%%"%(metrics(rad,cent,n)*100),fill="white")
            ims.append((im,n+" yellow=source cyan=model"))
        p["montage"](ims,O/filename,cols=min(3,len(ims)),cell=384)
    for idx,n in enumerate(order):
        active.append(n);before={k:metrics(R,C,k) for k in active};oldR=R.copy();oldC=C.copy()
        cost=loss(R,C,active);iters=0
        for i in range(200):
            if time.monotonic()-start>1050:break
            delta=np.zeros_like(R);weight=np.zeros_like(R);shift=np.zeros_like(C)
            for k in active:
                d,l,r=target_views[k];pp=projected(R,C,d)
                low=pp.min(axis=1);high=pp.max(axis=1)
                shift+=((l+r-low-high)/2)[:,None]*d[None,:]
                for dd,bound in ((d,r),(-d,-l)):
                    dot=xy@dd;proj=projected(R,C,dd);ids=np.argmax(proj,axis=1)
                    err=bound-proj.max(axis=1)
                    err*=1+.65*np.exp(-((z-.28)/.12)**2)
                    ww=np.exp(-(np.angle(np.exp(1j*(t[None,:]-t[ids,None])))/.45)**2)
                    delta+=ww*err[:,None]*np.maximum(dot[None,:],0);weight+=ww
            improved=False
            for step in (.25,.10,.04):
                tc=gaussian_filter1d(C+step*.55*shift/len(active),1.4,axis=0)
                tr=np.clip(gaussian_filter(R+step*.65*delta/np.maximum(weight,1),(1.0,2.2),mode=("nearest","wrap")),.0001,.55)
                # Taper crown without a hard full-width cap.
                tr[-1]=.0001
                v=loss(tr,tc,active)
                # Do not improve a new view by substantially degrading earlier views.
                keep=all(metrics(tr,tc,k)>=before[k]-.02 for k in active[:-1])
                if v<cost-1e-10 and keep:
                    R,C,cost=tr,tc,v;improved=True;break
            iters=i+1
            if not improved:break
        after={k:metrics(R,C,k) for k in active}
        ok=all(v>=.90 for v in after.values())
        review(R,C,active,"step_%02d_%s_overlay.jpg"%(idx+1,n))
        history.append({"step":idx+1,"added":n,"before":before,"after":after,"iterations":iters,"passed_90":ok,"prior_views_retained":all(after[k]>=before[k]-.02 for k in active[:-1])})
        A["sequential_geometry"]={"steps":history,"metric":"separated silhouette projection IoU; not full anatomical quality","gate":.90}
        save()
        if not ok:
            # Save the diagnostic for this rejected stage. Do not add any
            # further source views or generate other anatomical parts.
            A["blocked_at_view"]=n
            break
        accepted.append(n)
    prev=[metrics(R,C,n) for n in order]
    A["surface_correction"]={"method":"sequential view fitting from front only with per-view regression and retention gate","accepted_views":accepted,"attempted_views":active,"full_view_fit_complete":len(accepted)==len(order),"independent_parts":"source masks only; head base geometry only"}
    # Retain even failed stage as an explicitly incomplete head base review.
    # Build the actual closed surface, with independently moving section centers.
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    verts=[(float(C[j,0]+R[j,k]*xy[k,0]),float(C[j,1]+R[j,k]*xy[k,1]),float(z[j])) for j in range(H) for k in range(N)]
    verts.extend([(float(C[0,0]),float(C[0,1]),0),(float(C[-1,0]),float(C[-1,1]),1.0002)])
    faces=[];uvs=[]
    for j in range(H-1):
        for k in range(N):
            kn=(k+1)%N;faces.append((j*N+k,j*N+kn,(j+1)*N+kn,(j+1)*N+k))
            u0=k/N;u1=(k+1)/N;v0=j/(H-1);v1=(j+1)/(H-1)
            uvs.append(((u0,v0),(u1,v0),(u1,v1),(u0,v1)))
    for k in range(N):
        kn=(k+1)%N
        faces.extend([(H*N,kn,k),(H*N+1,(H-1)*N+k,(H-1)*N+kn)])
        uvs.extend([((k/N,0),((k+1)/N,0),(k/N,0)),((k/N,1),(k/N,1),((k+1)/N,1))])
    mesh=bpy.data.meshes.new("Lucia head base closed surface");mesh.from_pydata(verts,[],faces);mesh.update()
    obj=bpy.data.objects.new("Lucia_head_base_ONLY",mesh);bpy.context.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name="P364 separated skin UV")
    for poly,coords in zip(mesh.polygons,uvs):
        poly.use_smooth=True
        for li,co in zip(poly.loop_indices,coords):uv.data[li].uv=co
    import bmesh
    bm=bmesh.new();bm.from_mesh(mesh)
    bad=sum(not e.is_manifold for e in bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    assert bad==0
    mat=bpy.data.materials.new("Head base clay");mat.diffuse_color=(.63,.48,.40,1);obj.data.materials.append(mat)
    tex=bpy.data.materials.new("P364 provisional separated skin appearance");tex.use_nodes=True
    nodes=tex.node_tree.nodes;bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.65
    # Project the original images onto the corrected surface rather than
    # stretching the old strip. UV samples use the same calibrated cameras.
    W,T=4096,1024
    u=np.arange(W)*2*np.pi/W
    zz=np.linspace(1,0,T)
    zi=zz*(H-1);ti=np.arange(W)*N/W
    yi,xi=np.meshgrid(zi,ti,indexing="ij")
    radius=map_coordinates(R,[yi,xi],order=1,mode="grid-wrap")
    X=np.interp(zz,z,C[:,0])[:,None]+radius*np.sin(u)[None,:]
    Y=np.interp(zz,z,C[:,1])[:,None]-radius*np.cos(u)[None,:]
    accum=np.zeros((T,W,3),np.float32);den=np.zeros((T,W),np.float32)
    for n,a,d,l,r,q,cx,h in views:
        if n not in active:continue
        aa=math.radians(a);diff=np.angle(np.exp(1j*(u-aa)))
        ids=np.flatnonzero(abs(diff)<math.pi/2)
        sx=cx+h*(X[:,ids]*d[0]+Y[:,ids]*d[1])
        sy=np.broadcast_to(q["top"]+h*(1-zz[:,None]),sx.shape)
        m=map_coordinates(q["skin_only"].astype(np.float32),[sy,sx],order=1,mode="constant",cval=0)
        w=np.cos(diff[ids])[None,:]**8*np.clip((m-.2)/.7,0,1)
        rgb=np.stack([map_coordinates(q["rgb"][:,:,k].astype(np.float32),[sy,sx],order=1,mode="nearest") for k in range(3)],axis=-1)
        accum[:,ids]+=rgb*w[:,:,None];den[:,ids]+=w
    valid=den>.0001
    accum[valid]/=den[valid,None]
    # Unobserved patches get a neutral nearby skin color rather than dark background.
    from scipy.ndimage import distance_transform_edt
    if valid.any() and not valid.all():
        nearest=distance_transform_edt(~valid,return_distances=False,return_indices=True)
        accum[~valid]=accum[nearest[0][~valid],nearest[1][~valid]]
    Image.fromarray(np.uint8(np.clip(accum,0,255))).save(O/"surface_projected_4k.png")
    A["projected_texture"]={"size":[W,T],"observed_weight_coverage":float(valid.mean()),"unobserved_fill":"nearest supported color","not_measured_albedo":True}
    img=bpy.data.images.load(str((O/"surface_projected_4k.png").resolve()));img.pack()
    nt=nodes.new("ShaderNodeTexImage");nt.image=img;nt.extension="REPEAT";nodes.active=nt
    tex.node_tree.links.new(nt.outputs["Color"],bs.inputs["Base Color"])
    A.update(mesh_generated=True,vertices=len(mesh.vertices),faces=len(mesh.polygons),nonmanifold_edges=bad,
             per_view_profile_proxy_iou=dict(zip(angles,prev)),regression=history,
             excluded_views=["right45: duplicate facing direction"],inferred_depth=True,
             native_source_sizes={n:list(q["rgb"].shape[:2][::-1]) for n,q in data.items()},
             texture_is_proxy=True,physical_scale_verified=False,
             limitations=["Only silhouettes constrain shape; no independent top/bottom views.","Facial details and ears are deferred; texture preview may show baked features.","Profile overlap is not an identity or anatomical quality score."])
    save()
    scene=bpy.context.scene;scene.render.engine="BLENDER_WORKBENCH"
    scene.render.resolution_x=512;scene.render.resolution_y=512;scene.render.resolution_percentage=100
    scene.display.shading.light="STUDIO";scene.display.shading.color_type="MATERIAL"
    scene.display.shading.show_shadows=True;scene.display.shading.show_cavity=True
    scene.display.shading.background_type="WORLD";scene.world.color=(.10,.10,.10)
    scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=95
    cam=bpy.data.objects.new("ReviewCamera",bpy.data.cameras.new("ReviewCamera"));scene.collection.objects.link(cam);scene.camera=cam
    cam.data.type="ORTHO";cam.data.ortho_scale=1.24
    def render(a,elev,name):
        aa=math.radians(a);ee=math.radians(elev);center=Vector((0,0,.5))
        cam.location=center+Vector((math.sin(aa)*math.cos(ee),-math.cos(aa)*math.cos(ee),math.sin(ee)))*3
        cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
        scene.render.filepath=str((O/name).resolve());bpy.ops.render.render(write_still=True)
    labels=[("front",0,0),("left45",45,0),("left90",90,0),("back",180,0),("right90",270,0),("right45",315,0),("top",0,89),("bottom",0,-89)]
    for kind in ("clay","texture"):
        if kind=="texture":
            obj.data.materials[0]=tex;scene.display.shading.color_type="TEXTURE"
        items=[]
        for n,a,e in labels:
            file=kind+"_"+n+".jpg";render(a,e,file);items.append((Image.open(O/file).copy(),n))
        p["montage"](items,O/(kind+"_review.jpg"),cols=4,cell=384)
    # Native reference and untextured mesh side-by-side, independently inspectable.
    items=[]
    for n in angles:
        items.extend([(Image.open(src/"native"/("bald_"+n+".png")).copy(),n+" source"),(Image.open(O/("clay_"+n+".jpg")).copy(),n+" clay")])
    p["montage"](items,O/"source_mesh_review.jpg",cols=2,cell=384)
    # Fixed-camera overlay against the original native images; no per-view
    # resizing of the model after rendering. Texture appearance and geometry
    # are evaluated separately; the reference contains yet-unbuilt parts.
    from scipy.ndimage import binary_erosion
    from PIL import ImageChops
    overlay_items=[]; overlay_metrics={}
    scene.render.image_settings.file_format="PNG"
    scene.render.image_settings.color_mode="RGB"
    scene.display.shading.light="FLAT"
    scene.display.shading.show_shadows=False
    scene.display.shading.show_cavity=False
    scene.display.shading.background_type="WORLD"
    scene.world.color=(0,0,0)
    for n,a,d,l,u,q,cx,h in views:
        # Reference mapped into exactly the orthographic camera pixel frame.
        S=512; k=1.24*h/S
        transform=(k,0,cx-k*S/2,0,k,q["top"]+h/2-k*S/2)
        ref=Image.fromarray(q["rgb"]).transform((S,S),Image.Transform.AFFINE,transform,Image.Resampling.BICUBIC,fillcolor=(0,0,0))
        raw_rm=np.asarray(Image.fromarray(q["mask"].astype(np.uint8)*255).transform((S,S),Image.Transform.AFFINE,transform,Image.Resampling.NEAREST))>127
        rm=np.asarray(Image.fromarray(q["base_shape"].astype(np.uint8)*255).transform((S,S),Image.Transform.AFFINE,transform,Image.Resampling.NEAREST))>127
        jaw_rm=np.asarray(Image.fromarray(q["jaw_target"].astype(np.uint8)*255).transform((S,S),Image.Transform.AFFINE,transform,Image.Resampling.NEAREST))>127
        obj.data.materials[0]=mat;mat.diffuse_color=(1,1,1,1)
        scene.display.shading.color_type="MATERIAL"
        render(a,0,"overlay_mask_"+n+".png")
        gm=np.asarray(Image.open(O/("overlay_mask_"+n+".png")).convert("RGB")).max(axis=2)>127
        obj.data.materials[0]=tex;scene.display.shading.color_type="TEXTURE"
        render(a,0,"overlay_texture_"+n+".png")
        pic=Image.open(O/("overlay_texture_"+n+".png")).convert("RGB")
        inter=rm&gm;union=rm|gm
        iou=float(inter.sum()/max(1,union.sum()))
        # The intersection alone cannot reward missing coverage.
        ra=np.asarray(ref,dtype=np.float32);pa=np.asarray(pic,dtype=np.float32)
        mae=float(np.abs(ra[inter]-pa[inter]).mean()/255) if inter.any() else 1.
        rgb=np.asarray(Image.blend(ref,pic,.5)).copy()
        rgb[rm&~gm]=[255,70,70];rgb[gm&~rm]=[60,160,255]
        border_r=rm&~binary_erosion(rm);border_g=gm&~binary_erosion(gm)
        rgb[border_r]=[255,190,50];rgb[border_g]=[60,255,220]
        rgb[border_r&border_g]=[255,255,255]
        over=Image.fromarray(rgb)
        over.save(O/("overlay_"+n+".jpg"),quality=96)
        overlay_items.extend([(ref,n+" registered source"),(pic,n+" flat texture"),(over,n+" overlap IoU "+str(round(iou*100,1))+"%")])
        jaw_band=np.broadcast_to(jaw_rm.any(axis=1)[:,None],gm.shape)
        raw_iou=float((raw_rm&gm).sum()/max(1,(raw_rm|gm).sum()))
        jaw_iou=float((jaw_rm&gm).sum()/max(1,(jaw_rm|(gm&jaw_band)).sum()))
        dimensions={}
        for name,dim in source_dims[n]["stations"].items():
            row=int(round(S/2+(0.5-dim["z"])*S/1.24))
            row=int(np.clip(row,0,S-1))
            xs=np.flatnonzero(gm[row]);refxs=np.flatnonzero(rm[row])
            measured=float((xs[-1]-xs[0]+1)*1.24/S) if len(xs) else 0.
            target=float((refxs[-1]-refxs[0]+1)*1.24/S) if len(refxs) else 0.
            dimensions[name]={"source_ratio":target,"render_ratio":measured,"relative_error":abs(measured-target)/max(target,1e-6),"source_native_px":dim["base_width_px"]}
        overlay_metrics[n]={"dimensions":dimensions,"rendered_mask_iou":iou,"raw_full_reference_iou":raw_iou,"jaw_region_iou":jaw_iou,"intersection_rgb_mae":mae,"reference_only_pixels":int((rm&~gm).sum()),"mesh_only_pixels":int((gm&~rm).sum())}
    p["montage"](overlay_items,O/"surface_overlay_review.jpg",cols=3,cell=384)
    A["actual_render_overlay"]={"comparison_target":"separated smooth head base, full source separately scored","views":overlay_metrics,"min_mask_iou":min(v["rendered_mask_iou"] for v in overlay_metrics.values()),"mask_target":.90,"all_observed_mask_target_met":all(v["rendered_mask_iou"]>=.90 for v in overlay_metrics.values()),"unobserved_views":["right45","top","bottom"],"notes":["Fixed orthographic registration based on native crop, no post-render fit.","Red=source only; blue=mesh only; yellow=source outline; cyan=mesh outline.","RGB MAE is diagnostic only; baked features, original shading and source background are not verified albedo.","No anatomical approval from overlap alone."]}
    dim_rows=[]
    for n,v in overlay_metrics.items():
        for label,m in v["dimensions"].items():
            dim_rows.append((n,label,m))
    dim_pass=bool(dim_rows) and all(m["relative_error"]<=.10 for _,_,m in dim_rows)
    A["dimension_test"]={"tolerance":.10,"passed":dim_pass,"count":len(dim_rows),"worst_relative_error":max(m["relative_error"] for _,_,m in dim_rows) if dim_rows else None,"basis":"rendered width versus registered native base mask"}
    chart=Image.new("RGB",(1000,80+len(dim_rows)*28),(32,32,35));dr=ImageDraw.Draw(chart)
    dr.text((15,15),"P365 SOURCE vs BLENDER - normalized width / depth",fill="white")
    dr.text((15,43),"view / station                          source          model           error",fill="white")
    for i,(n,label,m) in enumerate(dim_rows):
        dr.text((15,75+i*28),"%s / %-20s          %.4f          %.4f          %.1f%%"%(n,label,m["source_ratio"],m["render_ratio"],100*m["relative_error"]),fill=(115,235,170) if m["relative_error"]<=.10 else (255,105,90))
    chart.save(O/"dimension_comparison.jpg",quality=95)
    save()
    mat.diffuse_color=(.63,.48,.40,1)
    scene.render.image_settings.file_format="JPEG"
    scene.display.shading.light="STUDIO"
    scene.display.shading.show_shadows=True
    scene.display.shading.show_cavity=True
    scene.world.color=(.10,.10,.10)
    bpy.ops.object.select_all(action="DESELECT");obj.select_set(True);bpy.context.view_layer.objects.active=obj
    bpy.ops.wm.save_as_mainfile(filepath=str((O/"head_base_INCOMPLETE.blend").resolve()),compress=True)
    bpy.ops.export_scene.gltf(filepath=str((O/"head_base_INCOMPLETE.glb").resolve()),export_format="GLB",use_selection=True)
    A.update(status="review_only",quality_pass=False,reason="Anatomical identity and missing directions unverified; manual review before next part")
    # The ear assets are deliberately not merged with the head. Start only
    # after the actual rendered base and jaw contour gates have passed.
    ear_ok=all(v["rendered_mask_iou"]>=.90 and v["jaw_region_iou"]>=.90 for v in overlay_metrics.values()) and len(accepted)==len(order) and dim_pass
    A["ear_stage"]={"started":False,"base_render_and_jaw_gate":ear_ok,"merged_into_head":False,"candidates":[]}
    save()
    if not ear_ok:return
    # Source-derived individual ear shell candidate. The side image supplies
    # the 2D outline and color; the front image supplies attachment/protrusion.
    # Interior relief and thickness are inferred, not measured 3D.
    from scipy.ndimage import map_coordinates as sample
    qfront=data["front"]
    front_view=next(v for v in views if v[0]=="front")
    _,_,_,_,_,_,fc,fh=front_view
    for sign,side,viewname,part,fp in ((-1,"L","right90","ear_L","ear_L"),(1,"R","left90","ear_R","ear_R")):
        A["ear_stage"]["started"]=True;save()
        n,aa,d,_,_,q,cx,h=next(v for v in views if v[0]==viewname)
        hh,ww=q["rgb"].shape[:2]
        poly=np.array(ear_polys[n][part])*np.array([ww-1,hh-1])
        center=poly.mean(axis=0)
        poly=np.vstack((poly,poly[0]))
        arc=np.r_[0,np.cumsum(np.linalg.norm(np.diff(poly,axis=0),axis=1))]
        tt=np.linspace(0,arc[-1],96,endpoint=False)
        ring=np.stack([np.interp(tt,arc,poly[:,k]) for k in range(2)],axis=1)
        ring=gaussian_filter1d(ring,1.1,axis=0,mode="wrap")
        measured_ear=source_dims[n]["parts"][part]
        ex0,ey0,ex1,ey1=measured_ear["native_bbox_px"]
        ring=(ring-ring.min(axis=0))/np.maximum(ring.max(axis=0)-ring.min(axis=0),1e-6)*np.array([ex1-ex0,ey1-ey0])+np.array([ex0,ey0])
        center=ring.mean(axis=0)
        frontpoly=np.array(ear_polys["front"][fp])*np.array([qfront["rgb"].shape[1]-1,qfront["rgb"].shape[0]-1])
        fx0,fy0,fx1,fy1=source_dims["front"]["parts"][fp]["native_bbox_px"]
        outer=(fx0-fc)/fh if sign<0 else (fx1-fc)/fh
        attach=(fx1-fc)/fh if sign<0 else (fx0-fc)/fh
        thickness=max(.007,abs(outer-attach))
        ev=[];ef=[];euv=[];K=12;M=96
        # Closed shell: front surface with a broad helix rim, recessed center,
        # and backside. Each ear has its own mesh and its own UV.
        for layer in range(2):
            for j in range(K):
                rj=(j+1)/K
                pp=center[None,:]+(ring-center[None,:])*rj
                for px,py in pp:
                    zz=float(1-(py-q["top"])/h)
                    yy=float((px-cx)/h/d[1])
                    relief=.48+.42*math.exp(-((rj-.83)/.15)**2)-.22*math.exp(-((rj-.45)/.23)**2)
                    x=attach+sign*thickness*(relief if layer==0 else .04)
                    ev.append((float(x),yy,zz));euv.append((float(px/(ww-1)),float(1-py/(hh-1))))
        for layer in range(2):
            off=layer*K*M
            for j in range(K-1):
                for k in range(M):
                    kn=(k+1)%M
                    ef.append((off+j*M+k,off+j*M+kn,off+(j+1)*M+kn,off+(j+1)*M+k))
            # Inner hole is capped with a polygon; outer rims joined below.
            ef.append(tuple(off+k for k in range(M)))
        for k in range(M):
            kn=(k+1)%M;i=(K-1)*M
            ef.append((i+k,i+kn,K*M+i+kn,K*M+i+k))
        em=bpy.data.meshes.new("Lucia isolated ear "+side);em.from_pydata(ev,[],ef);em.update()
        eo=bpy.data.objects.new("Lucia_ear_"+side+"_INCOMPLETE",em);bpy.context.collection.objects.link(eo)
        eu=em.uv_layers.new(name="Profile source UV")
        for face in em.polygons:
            face.use_smooth=True
            for li in face.loop_indices:eu.data[li].uv=euv[em.loops[li].vertex_index]
        eb=bmesh.new();eb.from_mesh(em);bad_ear=sum(not e.is_manifold for e in eb.edges);bmesh.ops.recalc_face_normals(eb,faces=list(eb.faces));eb.to_mesh(em);eb.free()
        assert bad_ear==0
        et=bpy.data.materials.new("Ear "+side+" source preview");et.use_nodes=True
        en=et.node_tree.nodes;ei=en.new("ShaderNodeTexImage");ei.image=bpy.data.images.load(str((src/"native"/("bald_"+n+".png")).resolve()));ei.image.pack();en.active=ei
        et.node_tree.links.new(ei.outputs["Color"],en.get("Principled BSDF").inputs["Base Color"]);em.materials.append(et)
        # Preserve one independent object per output; no joining or automatic integration.
        obj.hide_render=True
        scene.display.shading.color_type="TEXTURE"
        render(aa,0,"ear_"+side+"_profile.jpg")
        obj.hide_render=False
        bpy.ops.object.select_all(action="DESELECT");eo.select_set(True);bpy.context.view_layer.objects.active=eo
        bpy.ops.export_scene.gltf(filepath=str((O/("ear_"+side+"_INCOMPLETE.glb")).resolve()),export_format="GLB",use_selection=True)
        A["ear_stage"]["candidates"].append({"side":side,"source":n,"vertices":len(em.vertices),"nonmanifold_edges":bad_ear,"inferred_thickness":True,"source_measurement":measured_ear,"model_bbox_normalized":(np.max(ev,axis=0)-np.min(ev,axis=0)).tolist(),"quality_pass":False,"integrated":False})
        save()
        bpy.data.objects.remove(eo,do_unlink=True)
        # User requested one part at a time: stop after first candidate until
        # its real geometry and identity are visually verified.
        break

try:main()
except Exception as e:
    A["error"]=str(e);save();traceback.print_exc();raise
