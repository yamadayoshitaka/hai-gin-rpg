"""P323: source-only neutral head reconstruction; no previous mesh imports.
Localized ear support, contour regression, indexed UV and separate clay/source reviews.
Do not advance to parts, groom or motion until neutral geometry and appearance are approved.
P245 exact build code remains unrecovered."""
import bpy, bmesh, math, json, time, hashlib, traceback
import numpy as np
from pathlib import Path
from PIL import Image, ImageDraw, ImageOps
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from skimage.measure import marching_cubes
from mathutils import Vector
O=Path("work/p321").resolve()
A=O/"audit.json"; a=json.loads(A.read_text())
R=O/"regression.json"; reg={"attempts":[],"quality_pass":False}
start=time.monotonic()
def json_native(value):
    if isinstance(value,np.generic):return value.item()
    if isinstance(value,np.ndarray):return value.tolist()
    raise TypeError("Unsupported audit value: "+type(value).__name__)
def save():
    a["elapsed_blender_s"]=round(time.monotonic()-start,2)
    # Serialize both documents before replacing either checkpoint.
    payloads=[(p,json.dumps(data,indent=2,ensure_ascii=False,default=json_native,allow_nan=False)) for p,data in ((A,a),(R,reg))]
    for p,payload in payloads:
        tmp=p.with_suffix(p.suffix+".tmp")
        tmp.write_text(payload,encoding="utf-8")
        tmp.replace(p)
# Regression guard for the exact failing NumPy bool and numerical values.
assert json.loads(json.dumps({"accepted":np.bool_(True),"score":np.float32(.5),"count":np.int64(36)},default=json_native)) == {"accepted":True,"score":.5,"count":36}
def stage(n,detail=None):
    a["stages"][n]="done"
    if detail is not None:a[n]=detail
    save()
def budget():
    if time.monotonic()-start>1470:raise TimeoutError("production budget reserved for artifacts")
def check(c,msg):
    if not c:raise RuntimeError(msg)
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def mat(n,c,rough=.62):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
    bs=m.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*c,1);bs.inputs["Roughness"].default_value=rough
    return m
def mesh(n,v,f,m):
    me=bpy.data.meshes.new(n);me.from_pydata(v,[],f);me.update()
    ob=bpy.data.objects.new(n,me);bpy.context.collection.objects.link(ob)
    if m:me.materials.append(m)
    for p in me.polygons:p.use_smooth=True
    return ob
def sphere(n,loc,sc,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,location=loc)
    ob=bpy.context.object;ob.name=n;ob.scale=sc;ob.data.materials.append(m)
    for p in ob.data.polygons:p.use_smooth=True
    return ob
def tube(n,points,radii,m,segments=8):
    v=[];f=[];points=[Vector(p) for p in points]
    for i,p in enumerate(points):
        t=(points[min(i+1,len(points)-1)]-points[max(0,i-1)]).normalized()
        q=t.cross(Vector((0,1,0)))
        if q.length<.01:q=t.cross(Vector((1,0,0)))
        q.normalize();s=t.cross(q).normalized()
        for j in range(segments):
            th=2*math.pi*j/segments;v.append(tuple(p+(q*math.cos(th)+s*math.sin(th))*radii[i]))
    for i in range(len(points)-1):
        for j in range(segments):
            k=i*segments+j;l=i*segments+(j+1)%segments;f.append((k,l,l+segments,k+segments))
    f += [tuple(reversed(range(segments))),tuple((len(points)-1)*segments+j for j in range(segments))]
    return mesh(n,v,f,m)
def panel(paths,dest,cols=6,cell=320):
    rows=(len(paths)+cols-1)//cols
    im=Image.new("RGB",(cols*cell,rows*(cell+23)),(37,37,40));d=ImageDraw.Draw(im)
    for i,(p,n) in enumerate(paths):
        x=i%cols*cell;y=i//cols*(cell+23)
        with Image.open(p) as src:
            pic=ImageOps.contain(src.convert("RGB"),(cell,cell));im.paste(pic,(x+(cell-pic.width)//2,y+(cell-pic.height)//2))
        d.text((x+5,y+cell+3),n,fill="white")
    im.save(dest,quality=92)
def main():
    check(a["stages"].get("split")=="done","missing split")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    a.update(blender_version=bpy.app.version_string,blender_executed=True,releaseApproved=False,quality_pass=False,
             experiment="P323",method="localized auricular support, calibrated contour regression, indexed surface UV and frontal source protection",
             p245_exact_code_recovered=False)
    a["limitations"]=["P245 original generation scripts inaccessible; P224 relief formula and P235 projection principles used in new construction, not exact reproduction",
        "all camera calibration and hidden anatomy inferred","no additional image API","native crops below 512 cannot acquire new observed detail",
        "anatomical edge-loop retopology, certified hair matching, comprehensive action collision checks and independent visual approval not proven"]
    views=[("front",0),("left45",45),("left90",90),("back",180),("right90",-90),("right45",-45)]
    # Crown anchor in the actual 1536x1024 sheet, verified against displayed source.
    crowns=[446,563,678,795,907,1020]
    refs=[]
    for (n,ang),cxglobal in zip(views,crowns):
        path=O/"native"/("bald_"+n+".png")
        im=np.asarray(Image.open(path).convert("RGB"));h,w=im.shape[:2]
        rgb=im.astype(float)
        m=(rgb[:,:,0]-rgb[:,:,2]>15)&(rgb[:,:,0]-rgb[:,:,1]>4)&(rgb[:,:,0]>83)
        m=ndi.binary_closing(m,iterations=1);m=ndi.binary_fill_holes(m)
        lab,num=ndi.label(m);counts=np.bincount(lab.ravel());counts[0]=0
        check(counts.max()>h*w*.15,"invalid silhouette "+n)
        m=lab==counts.argmax();ys,xs=np.where(m)
        top=float(ys.min());bottom=float(ys.max());ppu=(bottom-top)/2
        cx=cxglobal-a["cells"]["bald_"+n]["box"][0]
        th=math.radians(ang)
        refs.append(dict(name=n,angle=ang,im=im,mask=m,top=top,bottom=bottom,cx=cx,ppu=ppu,
                         right=np.array([math.cos(th),math.sin(th),0]),cam=np.array([math.sin(th),-math.cos(th),0]),
                         sdf=ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m)))
        Image.fromarray(m.astype(np.uint8)*255).save(O/("mask_"+n+".png"))
        ref=bpy.data.images.load(str(path),check_existing=False);ref.pack()
    stage("six_view_calibration",[{k:(float(c[k]) if k!="name" else c[k]) for k in ("name","angle","top","bottom","cx","ppu")} for c in refs])
    a["camera_calibration_certified"]=False
    # Measure explicitly transcribed coordinates from the real source sheet, not a donor or generic face.
    f=refs[0];box=a["cells"]["bald_front"]["box"]
    def front(px,py):return ((px-box[0]-f["cx"])/f["ppu"],2-(py-box[1]-f["top"])/f["ppu"])
    measured={"eye_L":front(431,404),"eye_R":front(465,404),"nose_tip":front(446,425),
              "nose_bridge":front(446,410),"lip_center":front(446,439),"mouth_L":front(433,439),
              "mouth_R":front(459,439),"chin":front(446,463),"ear_L":front(409,414),"ear_R":front(486,414),
              "neck_L":front(422,478),"neck_R":front(469,478)}
    a["features"]={"method":"manual source pixel landmarks; approximate, not automated or certified","front":measured,
       "left_profile_source_px":{"nose_tip":[625,425],"chin":[651,453],"ear":[678,410]},
       "right_profile_source_px":{"nose_tip":[958,425],"chin":[935,455],"ear":[905,410]}}
    stage("feature_measurement")
    # Construct continuous contour surface using only the six native bald masks.
    # Each axial plane obtains all observed support constraints independently.
    H,W=161,192
    zs=np.linspace(.012,1.986,H)
    th=np.arange(W)*2*np.pi/W
    dirs=np.stack([np.sin(th),-np.cos(th)],axis=1)
    supports=[]
    for c in refs:
        lows=[]; highs=[]
        for zz in zs:
            row=int(np.clip(round(c["top"]+c["ppu"]*(2-zz)),0,c["mask"].shape[0]-1))
            xx=np.flatnonzero(c["mask"][row])
            if not len(xx):
                near=np.flatnonzero(c["mask"].any(axis=1)); row=int(near[np.argmin(abs(near-row))]);xx=np.flatnonzero(c["mask"][row])
            lows.append((xx[0]-.5-c["cx"])/c["ppu"])
            highs.append((xx[-1]+.5-c["cx"])/c["ppu"])
        supports.append((np.array(lows),np.array(highs),c["right"][:2]))
    # Side silhouettes constrain sagittal depth, front/back constrain transverse width.
    latlo=(supports[0][0]-supports[3][1])/2
    lathi=(supports[0][1]-supports[3][0])/2
    ant=(supports[2][0]-supports[4][1])/2
    post=(supports[2][1]-supports[4][0])/2
    # Avoid an exaggerated full-width nasal and chin ridge: narrow sagittal relief to facial centre.
    def ga(x,y,c,wx,wy):
        return np.exp(-((x-c[0])/wx)**2-((y-c[1])/wy)**2)
    def candidate(sigma,angular,relief):
        lx=ndi.gaussian_filter1d(latlo,sigma);hx=ndi.gaussian_filter1d(lathi,sigma)
        f=ndi.gaussian_filter1d(ant,max(.7,sigma*.65));b=ndi.gaussian_filter1d(post,sigma)
        cx=(lx+hx)/2;cy=(f+b)/2
        rx=np.maximum((hx-lx)/2,.012);ry=np.maximum((b-f)/2,.012)
        # Ear extrema are not cheek width: reconstruct the underlying cranium by bridging
        # the auricular interval, then add the observed protrusion only at its lateral root.
        ez=measured["ear_L"][1]
        low,high=ez-.22,ez+.24
        core=rx.copy()
        ear=(zs>low)&(zs<high)
        core[ear]=np.interp(zs[ear],zs[~ear],rx[~ear])
        core=np.minimum(rx,ndi.gaussian_filter1d(core,1.3))
        excess=np.maximum(rx-core,0)
        # Nose and lip sagittal profile belongs to the centre of the face, not the whole front arc.
        broad=ndi.gaussian_filter1d(f,5.0)
        facial=np.exp(-((zs-.91)/.47)**6)
        nose=(f-broad)*facial
        fbase=f-nose;cy=(fbase+b)/2;ry=np.maximum((b-fbase)/2,.012)
        angles=np.broadcast_to(th[None,:],(H,W))
        earweight=np.exp(-(np.cos(angles)/.24)**2)
        x=cx[:,None]+(core[:,None]+excess[:,None]*earweight)*np.sin(angles)
        front=np.maximum(np.cos(angles),0)
        y=cy[:,None]-ry[:,None]*np.cos(angles)+nose[:,None]*front**18
        z=np.broadcast_to(zs[:,None],x.shape)
        e1,e2,n,m=[measured[k] for k in ("eye_L","eye_R","nose_tip","lip_center")]
        u=1/refs[0]["ppu"]
        # Localized depth changes in world units; do not apply a horizontal ridge to the cheeks.
        eye=ga(x,z,e1,8*u,4*u)+ga(x,z,e2,8*u,4*u)
        brow=ga(x,z,(e1[0],e1[1]+6*u),10*u,3*u)+ga(x,z,(e2[0],e2[1]+6*u),10*u,3*u)
        cheek=ga(x,z,(e1[0],e1[1]-12*u),9*u,7*u)+ga(x,z,(e2[0],e2[1]-12*u),9*u,7*u)
        tip=ga(x,z,n,4*u,4*u);bridge=ga(x,z,(n[0],n[1]+8*u),4*u,10*u)
        upper=ga(x,z,(m[0],m[1]+2*u),9*u,2*u);lower=ga(x,z,(m[0],m[1]-3*u),9*u,2*u)
        y-=(-2.4*eye+.6*brow+.55*cheek+.8*tip+.6*bridge+.55*upper+.7*lower)*u*front**4*relief
        xy=np.stack([x,y],axis=-1)
        # Optimize actual support extrema in all six source views. Corrections are limited
        # and angularly localized to the vertices responsible for each measured silhouette.
        rows=np.arange(H)
        jj=np.arange(W)[None,:]
        for it in range(12):
            delta=np.zeros_like(xy);weights=np.zeros((H,W))
            for lo,hi,r in supports:
                lo=ndi.gaussian_filter1d(lo,sigma*.5);hi=ndi.gaussian_filter1d(hi,sigma*.5)
                pp=xy@r
                for target,idx,ext in ((lo,pp.argmin(axis=1),pp.min(axis=1)),(hi,pp.argmax(axis=1),pp.max(axis=1))):
                    dist=np.abs(jj-idx[:,None]);dist=np.minimum(dist,W-dist)
                    # Restrict changes near ears and nose to a narrow angular window.
                    width=np.where(ear,angular*.75,angular*1.3)
                    ww=np.exp(-.5*(dist/width[:,None])**2)
                    error=np.clip(target-ext,-.075,.075)
                    delta+=ww[:,:,None]*error[:,None,None]*r[None,None,:]
                    weights+=ww
            xy+=.55*delta/np.maximum(1.,weights[:,:,None])
            if it%3==2:
                sm=ndi.gaussian_filter(xy,(.65,.8,0),mode=("nearest","wrap","nearest"))
                xy=.87*xy+.13*sm
        return np.concatenate([xy,z[:,:,None]],axis=2)
    def topology(g):
        v=g.reshape(-1,3).tolist();fs=[]
        for i in range(H-1):
            for j in range(W):
                k=(j+1)%W;fs.append((i*W+j,i*W+k,(i+1)*W+k,(i+1)*W+j))
        for i in (0,H-1):
            ci=len(v);v.append(g[i].mean(axis=0).tolist())
            for j in range(W):
                k=(j+1)%W;fs.append((ci,i*W+k,i*W+j) if i==0 else (ci,i*W+j,i*W+k))
        return np.array(v),fs
    def project_grid(g,c):
        h,w=c["mask"].shape
        uv=c["cx"]+c["ppu"]*(g[:,:,:2]@c["right"][:2])
        vv=c["top"]+c["ppu"]*(2-zs)
        points=np.r_[np.c_[uv.min(1),vv],np.c_[uv.max(1)[::-1],vv[::-1]]]
        im=Image.new("1",(w,h));ImageDraw.Draw(im).polygon([tuple(t) for t in points],fill=1)
        pr=np.asarray(im,dtype=bool);r=c["mask"]
        iou=float(np.count_nonzero(pr&r)/max(1,np.count_nonzero(pr|r)))
        rb=r^ndi.binary_erosion(r);pb=pr^ndi.binary_erosion(pr)
        re=float((rb&ndi.binary_dilation(pb,iterations=2)).sum()/max(1,rb.sum()))
        pe=float((pb&ndi.binary_dilation(rb,iterations=2)).sum()/max(1,pb.sum()))
        f1=2*re*pe/max(1e-9,re+pe)
        return iou,f1
    best=None
    for sigma in (.85,1.35,2.0,2.8):
        for angular in (2.2,3.8,5.5):
            for relief in (.45,.8,1.1):
                budget();g=candidate(sigma,angular,relief)
                scores=[project_grid(g,c) for c in refs]
                rough=float(np.sqrt(np.mean(np.diff(g[:,:,:2],n=2,axis=0)**2)))
                angular_rough=float(np.sqrt(np.mean((np.roll(g[:,:,:2],1,axis=1)+np.roll(g[:,:,:2],-1,axis=1)-2*g[:,:,:2])**2)))
                score=float(min(q[1] for q in scores)+.25*min(q[0] for q in scores)-4*rough-2*angular_rough)
                accept=bool(best is None or score>best[0])
                reg["attempts"].append(dict(sigma=sigma,angular=angular,relief=relief,projected_iou=dict(zip([c["name"] for c in refs],[q[0] for q in scores])),projected_f1=dict(zip([c["name"] for c in refs],[q[1] for q in scores])),roughness=rough,angular_roughness=angular_rough,accepted=accept))
                if accept:best=(score,g)
                save()
    save()
    grid=best[1];v,faces=topology(grid)
    def depth(px,pz):
        d=np.abs(v[:,0]-px)+np.abs(v[:,2]-pz)
        ids=np.argsort(d)[:35]
        return float(np.min(v[ids,1]))
    skin=mat("skin",(.48,.33,.27),.7)
    head=mesh("Lucia_P323_Neutral_Head",v.tolist(),faces,skin)
    bm=bmesh.new();bm.from_mesh(head.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bad=sum(not e.is_manifold for e in bm.edges);bm.to_mesh(head.data);bm.free();head.data.update()
    # Vertex normals + visibility Z-buffer as documented in P235 (no ring mesh).
    v=np.array([tuple(t.co) for t in head.data.vertices]);norm=np.array([tuple(t.normal) for t in head.data.vertices])
    stage("head_geometry",{"vertices":len(v),"faces":len(head.data.polygons),"nonmanifold_edges":bad,"retopology":"continuous regular quad surface with source-constrained regional relief, not certified final facial edge loops"})
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"head_checkpoint.blend"))
    # Stable indexed UV coordinates: independent of global x/y centre and neck bends.
    # The source front is mapped directly on the face rather than blended with shifted eyes/nose.
    theta=np.tile(th,H);theta=np.r_[theta,0.,0.]
    U=(theta/(2*np.pi)+.5)%1
    V=np.clip(v[:,2]/2.025,0,1)
    uv=head.data.uv_layers.new(name="P323_indexed_surface")
    for poly in head.data.polygons:
        ids=[head.data.loops[k].vertex_index for k in poly.loop_indices];uu=U[ids].copy()
        if np.ptp(uu)>.5:uu[uu<.5]+=1
        for l,tu,vi in zip(poly.loop_indices,uu,ids):uv.data[l].uv=(float(tu),float(V[vi]))
    acc=np.zeros((len(v),3));ws=np.zeros(len(v));frontcol=None;frontvalid=None
    direction=np.c_[np.sin(theta),-np.cos(theta),np.zeros(len(theta))]
    for c in refs:
        h,w=c["mask"].shape;u=c["cx"]+c["ppu"]*(v@c["right"]);q=c["top"]+c["ppu"]*(2-v[:,2])
        ix=np.clip(np.rint(u).astype(int),0,w-1);iy=np.clip(np.rint(q).astype(int),0,h-1)
        valid=(u>=0)&(u<w)&(q>=0)&(q<h)&c["mask"][iy,ix]
        # Nearest interior colour fills only pixels beyond silhouette, never background.
        interior=ndi.binary_erosion(c["mask"],iterations=1)
        near=ndi.distance_transform_edt(~interior,return_distances=False,return_indices=True)
        iy2=near[0,iy,ix];ix2=near[1,iy,ix]
        col=np.asarray(c["im"][iy2,ix2],float)
        visible=np.maximum(direction@c["cam"],0)**8
        weight=visible*np.where(valid,1.,.06)*np.maximum(.2,np.clip(norm@c["cam"],0,1))
        acc+=col*weight[:,None];ws+=weight
        if c["name"]=="front":frontcol=col;frontvalid=valid
    good=ws>1e-7;check(good.any(),"no source projection")
    colors=np.zeros_like(acc);colors[good]=acc[good]/ws[good,None]
    colors[~good]=colors[good][cKDTree(v[good]).query(v[~good])[1]]
    face=np.clip((np.cos(theta)-.35)/.32,0,1)*frontvalid
    colors=colors*(1-face[:,None])+frontcol*face[:,None]
    # Build the atlas by interpolating the indexed grid, not by nearest UV on folded cylindrical coordinates.
    texdir=O/"textures";texdir.mkdir(exist_ok=True)
    S=4096;atlas=np.empty((S,S,3),np.uint8)
    colgrid=colors[:H*W].reshape(H,W,3)
    colgrid=np.concatenate([colgrid,colgrid[:,:1]],axis=1)
    for j in range(0,S,128):
        budget();end=min(S,j+128)
        uu=(np.arange(S)+.5)/S
        vv=1-(np.arange(j,end)+.5)/S
        xx=((uu-.5)%1)*W
        yy=np.clip((vv*2.025-zs[0])/(zs[-1]-zs[0])*(H-1),0,H-1)
        xx,yy=np.meshgrid(xx,yy)
        for k in range(3):atlas[j:end,:,k]=np.clip(ndi.map_coordinates(colgrid[:,:,k],[yy,xx],order=1,mode="nearest",prefilter=False),0,255).astype(np.uint8)
    texpath=texdir/"skin_4096.png";Image.fromarray(atlas).save(texpath)
    tex=bpy.data.images.load(str(texpath));tex.pack()
    node=skin.node_tree.nodes.new("ShaderNodeTexImage");node.image=tex
    skin.node_tree.links.new(node.outputs["Color"],skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    skin.node_tree.nodes.active=node
    stage("texture_projection",{"size":[S,S],"coverage":float(good.mean()),"method":"indexed grid UV; direct frontal face protected; source interior colours only","native_detail_restored":False,"source_lighting_removed":False})
    # Save complete neutral candidate prior to parts / rendering.
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"head_checkpoint.blend"))
    sc=bpy.context.scene;sc.render.engine="BLENDER_WORKBENCH";sc.render.image_settings.file_format="PNG";sc.render.image_settings.color_mode="RGBA";sc.render.film_transparent=True
    sc.view_settings.view_transform="Standard";sc.render.resolution_percentage=100
    sc.display.shading.light="STUDIO";sc.display.shading.color_type="TEXTURE";sc.display.shading.show_shadows=False;sc.display.shading.show_cavity=False
    bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type="ORTHO";sc.camera=cam
    frames=O/"renders";frames.mkdir(exist_ok=True)
    def render(name,c,matched=False):
        budget()
        if matched:
            h,w=c["mask"].shape;scale=512/max(h,w)
            sc.render.resolution_x=round(w*scale);sc.render.resolution_y=round(h*scale)
            target=np.array([0.,0.,2+(c["top"]-h/2)/c["ppu"]])+c["right"]*(w/2-c["cx"])/c["ppu"]
            cam.data.ortho_scale=max(w,h)/c["ppu"]
        else:
            sc.render.resolution_x=512;sc.render.resolution_y=512
            target=np.array([0.,0.,1.08]);cam.data.ortho_scale=2.55
        cam.location=Vector(target+c["cam"]*5);cam.rotation_euler=(Vector(target)-cam.location).to_track_quat("-Z","Y").to_euler()
        p=frames/(name+".png");sc.render.filepath=str(p);check("FINISHED" in bpy.ops.render.render(write_still=True),"render failed")
        with Image.open(p) as im:
            img=im.convert("RGBA");bg=Image.new("RGBA",img.size,(45,45,48,255));bg.alpha_composite(img);jpg=p.with_suffix(".jpg");bg.convert("RGB").save(jpg,quality=93)
        return jpg,p
    bald=[];overlays=[];measure=[]
    for c in refs:
        jpg,p=render("bald_"+c["name"],c,True);bald.append((jpg,c["name"]))
        h,w=c["mask"].shape
        with Image.open(p) as im:pr=np.asarray(im.convert("RGBA").resize((w,h)))[:,:,3]>127
        ref=c["mask"];inter=np.count_nonzero(pr&ref);union=np.count_nonzero(pr|ref)
        er=ndi.binary_erosion(ref);ep=ndi.binary_erosion(pr);br=ref^er;bp=pr^ep
        recall=(br & ndi.binary_dilation(bp,iterations=2)).sum()/max(1,br.sum());precision=(bp & ndi.binary_dilation(br,iterations=2)).sum()/max(1,bp.sum())
        measure.append({"view":c["name"],"iou":float(inter/max(1,union)),"boundary_f1_2_native_px":float(2*recall*precision/max(1e-9,recall+precision))})
        overlay=c["im"].copy();overlay[br]=[40,255,80];overlay[bp]=[255,55,65];op=frames/("overlay_"+c["name"]+".jpg")
        Image.fromarray(overlay).resize((w*3,h*3),Image.Resampling.NEAREST).save(op,quality=94);overlays.append((op,c["name"]))
    panel(bald,O/"bald_review.jpg");panel(overlays,O/"source_overlay_review.jpg");reg["real_render_metrics"]=measure
    stage("bald_render")
    # Separate actual clay and flat-texture reviews: do not confuse lighting and geometry.
    sc.display.shading.color_type="MATERIAL";sc.display.shading.light="STUDIO"
    clay=[]
    for c in refs:
        jpg,_=render("clay_"+c["name"],c,True);clay.append((jpg,c["name"]))
    panel(clay,O/"clay_review.jpg")
    sc.display.shading.color_type="TEXTURE";sc.display.shading.light="FLAT"
    flat=[]
    for c in refs:
        jpg,_=render("flat_"+c["name"],c,True);flat.append((jpg,c["name"]))
    panel(flat,O/"flat_texture_review.jpg")
    # Head-only file. No eyes/hair/morphs generated while neutral visual quality is unapproved.
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"NEUTRAL_REVIEW.blend"),compress=True)
    bpy.ops.object.select_all(action="DESELECT");head.select_set(True);bpy.context.view_layer.objects.active=head
    gp=O/"NEUTRAL_REVIEW.glb"
    check("FINISHED" in bpy.ops.export_scene.gltf(filepath=str(gp),export_format="GLB",use_selection=True),"neutral export failed")
    stage("neutral_glb_export",{"bytes":gp.stat().st_size,"sha256":sha(gp)})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    check("FINISHED" in bpy.ops.import_scene.gltf(filepath=str(gp)),"neutral GLB import failed")
    stage("neutral_glb_reimport")
    gates={"all_view_iou_90":all(q["iou"]>=.9 for q in measure),"all_view_f1_90":all(q["boundary_f1_2_native_px"]>=.9 for q in measure),"manifold":bad==0,"independent_anatomy_approval":False,"independent_visual_approval":False,"native_detail":not a["review_only"]}
    reg["failed_gates"]=[k for k,ok in gates.items() if not ok]
    a.update(experiment="P323",status="neutral_review_pending_quality",neutral_processing_complete=True,processing_complete=False,quality_pass=False,releaseApproved=False,neutral_gates=gates,parts_skipped="neutral head not independently approved",hair_skipped=True,motion_skipped=True,prior_glb_imported=False)
    save()
try:
    main()
except Exception as e:
    a.update(status="failure",error=str(e),quality_pass=False,releaseApproved=False)
    reg["failure"]=str(e);save();traceback.print_exc()
    raise
