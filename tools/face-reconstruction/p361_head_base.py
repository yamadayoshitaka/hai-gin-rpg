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
A={"stage":"head_base_only","status":"failure","releaseApproved":False,"quality_pass":False,"mesh_generated":False,"image_generation_api_calls":0}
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
    # Normalize source aspect ratio isotropically, register on upper cranial center.
    targets=[]; views=[]
    for n,a in angles.items():
        q=data[n];h=q["bottom"]-q["top"]
        cx=float(np.median(q["center"][145:365]))
        l=np.interp(1-z,np.linspace(0,1,1024),(q["center"]-q["radius"]-cx)/h)
        r=np.interp(1-z,np.linspace(0,1,1024),(q["center"]+q["radius"]-cx)/h)
        # Separate later anatomical attachments: remove narrow row spikes from
        # ear/nose/lip silhouettes, retaining the broad observed skull/neck.
        l=gaussian_filter1d(l,3);r=gaussian_filter1d(r,3)
        d=np.array([math.cos(math.radians(a)),math.sin(math.radians(a))])
        views.append((n,a,d,l,r,q,cx,h))
        targets.extend([(d,r),(-d,-l)])
    # Initial continuous cross-sectional surface from calibrated silhouette planes.
    # Missing directions are inferred, and concavities cannot be recovered here.
    R=np.full((H,N),.30)
    for d,b in targets:
        dot=xy@d
        v=np.where(dot[None,:]>.04,b[:,None]/np.maximum(dot[None,:],.04),10.)
        R=np.minimum(R,np.maximum(.008,v))
    R=np.clip(gaussian_filter(R,(2.0,5.0),mode=("nearest","wrap")),.008,.55)
    def score(r):
        vals=[]
        for n,a,d,l,u,q,cx,h in views:
            pp=r*(xy@d)[None,:]
            lo=pp.min(axis=1);hi=pp.max(axis=1)
            overlap=np.maximum(0,np.minimum(u,hi)-np.maximum(l,lo)).sum()
            union=(np.maximum(u,hi)-np.minimum(l,lo)).sum()
            vals.append(float(overlap/max(union,1e-9)))
        return vals
    # Iterative bounded regression against all original view profiles.
    history=[]; prev=score(R)
    for i in range(1000):
        if time.monotonic()-start>1250:break
        delta=np.zeros_like(R);weight=np.zeros_like(R)
        for d,b in targets:
            dd=xy@d;proj=R*dd[None,:]
            ids=np.argmax(proj,axis=1)
            err=b-proj.max(axis=1)
            w=np.exp(-((np.angle(np.exp(1j*(t[None,:]-t[ids,None]))))/.20)**2)
            delta+=w*err[:,None]*np.maximum(dd[None,:],0);weight+=w
        trial=np.clip(gaussian_filter(R+.35*delta/np.maximum(weight,1),(0.8,1.5),mode=("nearest","wrap")),.006,.55)
        now=score(trial);accept=min(now)>=min(prev)-1e-5 and np.mean(now)>np.mean(prev)+1e-7
        history.append({"iteration":i+1,"per_view_proxy_iou":now,"accepted":bool(accept)})
        if not accept:break
        R=trial;prev=now
    # Closed radial surface; top and base caps are explicitly triangulated.
    # Actual head height is normalized (not a measured P245 physical scale).
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    verts=[(float(R[j,k]*xy[k,0]),float(R[j,k]*xy[k,1]),float(z[j])) for j in range(H) for k in range(N)]
    verts.extend([(0,0,0),(0,0,1)])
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
    uv=mesh.uv_layers.new(name="P360 angular proxy")
    for poly,coords in zip(mesh.polygons,uvs):
        poly.use_smooth=True
        for li,co in zip(poly.loop_indices,coords):uv.data[li].uv=co
    import bmesh
    bm=bmesh.new();bm.from_mesh(mesh)
    bad=sum(not e.is_manifold for e in bm.edges)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    assert bad==0
    mat=bpy.data.materials.new("Head base clay");mat.diffuse_color=(.63,.48,.40,1);obj.data.materials.append(mat)
    tex=bpy.data.materials.new("P360 provisional baked appearance");tex.use_nodes=True
    nodes=tex.node_tree.nodes;bs=nodes.get("Principled BSDF");bs.inputs["Roughness"].default_value=.65
    img=bpy.data.images.load(str((src/"bald_360_strip.png").resolve()));img.pack()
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
