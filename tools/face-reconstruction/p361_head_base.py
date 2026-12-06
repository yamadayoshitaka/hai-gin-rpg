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
A={"revision":"P362","stage":"head_base_only","status":"failure","releaseApproved":False,"quality_pass":False,"mesh_generated":False,"image_generation_api_calls":0}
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
    # Independent width/depth from cardinal silhouettes, not a radial visual hull.
    card={n:(l,r) for n,a,d,l,r,q,cx,h in views if n in ("left90","right90")}
    front_targets=[(d,b) for d,b,n in targets if n in ("front","back")]
    xp=np.mean([b for d,b in front_targets if d[0]>.9],axis=0)
    xn=-np.mean([b for d,b in front_targets if d[0]<-.9],axis=0)
    yp=(card["left90"][1]-card["right90"][0])/2
    yn=(card["left90"][0]-card["right90"][1])/2
    # Limit the anterior narrow nose/lip spikes: they are separate geometry later.
    yn=.60*gaussian_filter1d(yn,5)+.40*gaussian_filter1d(yn,2)
    yp=gaussian_filter1d(yp,4)
    C=np.stack([(xp+xn)/2,(yp+yn)/2],axis=1)
    C=gaussian_filter1d(C,3,axis=0)
    rx=np.maximum(.005,gaussian_filter1d((xp-xn)/2,4))
    ry=np.maximum(.005,gaussian_filter1d((yp-yn)/2,4))
    # Smooth rounded crown with a pole rather than a flat fan at full radius.
    cap=z>.84
    for rr in (rx,ry):
        anchor=float(np.interp(.84,z,rr))
        taper=anchor*np.sqrt(np.maximum(0,1-((z[cap]-.84)/.16)**2))
        blend=np.clip((z[cap]-.84)/.055,0,1)
        rr[cap]=(1-blend)*rr[cap]+blend*taper
        rr[-1]=.0001
    # Elliptic cross sections keep ear and jaw profiles anatomically local.
    R=1/np.sqrt((xy[None,:,0]/rx[:,None])**2+(xy[None,:,1]/ry[:,None])**2)
    prior=R.copy()
    raw_targets=[(d,r,n) for n,a,d,l,r,q,cx,h in views]+[(-d,-l,n) for n,a,d,l,r,q,cx,h in views]
    # Use cardinal corrected profiles as main targets. Oblique reference has
    # unmatched ear and facial features; it is evaluated but not a hard hull.
    fit=[(d,b,n) for d,b,n in targets if n!="left45"]
    def projection(r,d):
        return r*(xy@d)[None,:]+(C@d)[:,None]
    def score(r):
        vals=[]
        for n,a,d,l,u,q,cx,h in views:
            pp=projection(r,d);lo=pp.min(axis=1);hi=pp.max(axis=1)
            overlap=np.maximum(0,np.minimum(u,hi)-np.maximum(l,lo)).sum()
            union=(np.maximum(u,hi)-np.minimum(l,lo)).sum()
            vals.append(float(overlap/max(union,1e-9)))
        return vals
    def loss(r):
        e=[]
        for d,b,n in fit:
            pred=projection(r,d).max(axis=1)
            e.append(float(np.mean((pred-b)**2)))
        # Prevent angular ridges, especially in the jaw and ear area.
        return float(np.mean(e)+.15*np.mean((r-prior)**2)+.3*np.mean((r-np.roll(r,1,axis=1))**2))
    history=[];prev=score(R);cost=loss(R)
    for i in range(1000):
        if time.monotonic()-start>1150:break
        delta=np.zeros_like(R);weight=np.zeros_like(R)
        for d,b,n in fit:
            dd=xy@d;proj=projection(R,d);ids=np.argmax(proj,axis=1)
            err=b-proj.max(axis=1)
            w=np.exp(-(np.angle(np.exp(1j*(t[None,:]-t[ids,None])))/.48)**2)
            delta+=w*err[:,None]*np.maximum(dd[None,:],0);weight+=w
        improved=False
        for step in (.25,.10,.04):
            trial=gaussian_filter(R+step*delta/np.maximum(weight,1),(1.2,3.0),mode=("nearest","wrap"))
            trial=np.clip(trial,prior*.82,prior*1.18)
            trial[-1]=prior[-1]
            now=loss(trial)
            if now<cost-1e-10:
                R=trial;cost=now;prev=score(R);improved=True;break
        history.append({"iteration":i+1,"corrected_profile_loss":cost,"raw_profile_proxy_iou":prev,"accepted":improved})
        if not improved:break
    A["surface_correction"]={"method":"moving-center elliptical sections with bounded smooth profile regression","ear_exclusion":"front/back interpolated skull contour over attachment zone","crown":"elliptic pole taper","jaw_neck":"independent sagittal center and smooth depth","separate_ear_mesh":False,"before_raw_profile_iou":score(prior),"after_raw_profile_iou":prev}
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
    uv=mesh.uv_layers.new(name="P362 surface projected UV")
    for poly,coords in zip(mesh.polygons,uvs):
        poly.use_smooth=True
        for li,co in zip(poly.loop_indices,coords):uv.data[li].uv=co
    import bmesh
    bm=bmesh.new();bm.from_mesh(mesh)
    bad=sum(not e.is_manifold for e in bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    assert bad==0
    mat=bpy.data.materials.new("Head base clay");mat.diffuse_color=(.63,.48,.40,1);obj.data.materials.append(mat)
    tex=bpy.data.materials.new("P362 provisional projected appearance");tex.use_nodes=True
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
        aa=math.radians(a);diff=np.angle(np.exp(1j*(u-aa)))
        ids=np.flatnonzero(abs(diff)<math.pi/2)
        sx=cx+h*(X[:,ids]*d[0]+Y[:,ids]*d[1])
        sy=np.broadcast_to(q["top"]+h*(1-zz[:,None]),sx.shape)
        m=map_coordinates(q["mask"].astype(np.float32),[sy,sx],order=1,mode="constant",cval=0)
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
        rm=np.asarray(Image.fromarray(q["mask"].astype(np.uint8)*255).transform((S,S),Image.Transform.AFFINE,transform,Image.Resampling.NEAREST))>127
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
        overlay_metrics[n]={"rendered_mask_iou":iou,"intersection_rgb_mae":mae,"reference_only_pixels":int((rm&~gm).sum()),"mesh_only_pixels":int((gm&~rm).sum())}
    p["montage"](overlay_items,O/"surface_overlay_review.jpg",cols=3,cell=384)
    A["actual_render_overlay"]={"views":overlay_metrics,"min_mask_iou":min(v["rendered_mask_iou"] for v in overlay_metrics.values()),"mask_target":.90,"all_observed_mask_target_met":all(v["rendered_mask_iou"]>=.90 for v in overlay_metrics.values()),"unobserved_views":["right45","top","bottom"],"notes":["Fixed orthographic registration based on native crop, no post-render fit.","Red=source only; blue=mesh only; yellow=source outline; cyan=mesh outline.","RGB MAE is diagnostic only; baked features, original shading and source background are not verified albedo.","No anatomical approval from overlap alone."]}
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
    save()
try:main()
except Exception as e:
    A["error"]=str(e);save();traceback.print_exc();raise
