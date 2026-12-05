"""P322: reconstruct entirely from the target sheet, no imported geometry.
P224 regional relief principles, newly implemented continuous calibrated contour mesh.
P245 exact source is unavailable; this is a new candidate, not verified P245 replication."""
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
             method="P322 six-view contour constrained continuous quad surface, P224 local relief, anatomical apertures and visibility-weighted image UV",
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
        smoothf=ndi.gaussian_filter1d(f,sigma*2.8)
        faceband=np.exp(-((zs-1.00)/.62)**6)
        nasal=(f-smoothf)*faceband
        f=f-nasal
        cx=(lx+hx)/2; cy=(f+b)/2
        rx=np.maximum((hx-lx)/2,.012);ry=np.maximum((b-f)/2,.012)
        # Continuous ellipse baseline with narrow local relief and calibrated outer support.
        x=cx[:,None]+rx[:,None]*dirs[:,0];y=cy[:,None]+ry[:,None]*dirs[:,1]
        fr=np.maximum(np.cos(th),0)[None,:]
        y+=nasal[:,None]*fr**12
        radial=np.stack([x-cx[:,None],y-cy[:,None]],axis=-1)
        scale=np.full((H,W),1.15)
        for lo,hi,r in supports:
            lo=ndi.gaussian_filter1d(lo,sigma);hi=ndi.gaussian_filter1d(hi,sigma)
            centre=cx*r[0]+cy*r[1];dot=radial@r
            pos=(hi-centre)[:,None]/np.maximum(dot,1e-8)
            neg=(lo-centre)[:,None]/np.minimum(dot,-1e-8)
            scale=np.minimum(scale,np.where(dot>=0,pos,neg))
        scale=np.clip(scale,.40,1.15)
        scale=ndi.gaussian_filter(scale,(sigma*.45,angular),mode=("nearest","wrap"))
        x=cx[:,None]+radial[:,:,0]*scale;y=cy[:,None]+radial[:,:,1]*scale
        z=np.broadcast_to(zs[:,None],x.shape)
        # P224 original regional sculpt equations, adapted from calibrated pixel units to world units.
        # A front-facing weighting and support protection preserve the observed side silhouette.
        e1,e2,n,m=[measured[k] for k in ("eye_L","eye_R","nose_tip","lip_center")]
        ppu=refs[0]["ppu"]; u=1/ppu
        eye=ga(x,z,e1,12*u,6*u)+ga(x,z,e2,12*u,6*u)
        brow=ga(x,z,(e1[0],e1[1]+9*u),15*u,4*u)+ga(x,z,(e2[0],e2[1]+9*u),15*u,4*u)
        cheek=ga(x,z,(e1[0]-2*u,e1[1]-18*u),15*u,10*u)+ga(x,z,(e2[0]+2*u,e2[1]-18*u),15*u,10*u)
        ridge=np.exp(-((z-n[1])/(13*u))**2)*np.exp(-((x-n[0])/(39*u))**4)*(1-np.exp(-((x-n[0])/(9*u))**2))
        tip=ga(x,z,n,7*u,5*u);bridge=ga(x,z,(n[0],n[1]+13*u),6*u,14*u)
        upper=ga(x,z,(m[0],m[1]+2*u),14*u,2.8*u);lower=ga(x,z,(m[0],m[1]-4*u),13*u,3*u);slit=ga(x,z,m,14*u,1.4*u)
        corner=ga(x,z,(m[0]-14*u,m[1]),3*u,4*u)+ga(x,z,(m[0]+14*u,m[1]),3*u,4*u)
        protected=np.ones_like(x)
        for lo,hi,r in supports:
            pp=x*r[0]+y*r[1];protected=np.minimum(protected,np.clip(np.minimum(pp-lo[:,None],hi[:,None]-pp)/(.045),0,1)**2)
        y-=(-4.2*eye+1.5*brow+1.5*cheek-7*ridge+1*tip+1.4*bridge+1.5*upper+2*lower-1.2*slit-.6*corner)*u*fr**3*protected*relief
        return np.stack([x,y,z],axis=-1)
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
        return float(np.count_nonzero(pr&r)/max(1,np.count_nonzero(pr|r)))
    best=None
    for sigma in (1.4,2.3,3.5,4.5):
        for angular in (2.,4.,6.):
            for relief in (.45,.8,1.15):
                budget();g=candidate(sigma,angular,relief)
                scores=[project_grid(g,c) for c in refs]
                rough=float(np.sqrt(np.mean(np.diff(g[:,:,:2],n=2,axis=0)**2)))
                score=float(min(scores)+.18*np.mean(scores)-3*rough)
                accept=bool(best is None or score>best[0])
                reg["attempts"].append(dict(sigma=sigma,angular=angular,relief=relief,projected_iou=dict(zip([c["name"] for c in refs],scores)),roughness=rough,accepted=accept))
                if accept:best=(score,g)
    save()
    grid=best[1];v,faces=topology(grid)
    def depth(px,pz):
        d=np.abs(v[:,0]-px)+np.abs(v[:,2]-pz)
        ids=np.argsort(d)[:35]
        return float(np.min(v[ids,1]))
    skin=mat("skin",(.48,.33,.27),.7)
    head=mesh("Lucia_P322_Contour_Head",v.tolist(),faces,skin)
    bm=bmesh.new();bm.from_mesh(head.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bad=sum(not e.is_manifold for e in bm.edges);bm.to_mesh(head.data);bm.free();head.data.update()
    # Vertex normals + visibility Z-buffer as documented in P235 (no ring mesh).
    v=np.array([tuple(t.co) for t in head.data.vertices]);norm=np.array([tuple(t.normal) for t in head.data.vertices])
    stage("head_geometry",{"vertices":len(v),"faces":len(head.data.polygons),"nonmanifold_edges":bad,"retopology":"continuous regular quad surface with source-constrained regional relief, not certified final facial edge loops"})
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"head_checkpoint.blend"))
    acc=np.zeros((len(v),3));ws=np.zeros(len(v))
    for c in refs:
        h,w=c["mask"].shape;u=c["cx"]+c["ppu"]*(v@c["right"]);q=c["top"]+c["ppu"]*(2-v[:,2])
        ix=np.clip(np.rint(u).astype(int),0,w-1);iy=np.clip(np.rint(q).astype(int),0,h-1)
        valid=(u>=0)&(u<w)&(q>=0)&(q<h)&c["mask"][iy,ix]
        d=v@c["cam"];zb=np.full(h*w,-100.);np.maximum.at(zb,(iy*w+ix)[valid],d[valid]);zb=ndi.maximum_filter(zb.reshape(h,w),size=3)
        weight=np.maximum(norm@c["cam"],0)**7*valid*(d>=zb[iy,ix]-.08)*np.minimum(1,ndi.distance_transform_edt(c["mask"])[iy,ix]/3)
        if c["name"]=="front":weight*=4
        if abs(c["angle"])==45:weight*=.85
        # Real sampled colors, no synthetic details labelled as observed.
        col=np.stack([ndi.map_coordinates(c["im"][:,:,k].astype(float),[q,u],order=1,mode="nearest",prefilter=False) for k in range(3)],axis=1)
        acc+=col*weight[:,None];ws+=weight
    good=ws>1e-7;check(good.any(),"no source projection")
    colors=np.zeros_like(acc);colors[good]=acc[good]/ws[good,None]
    colors[~good]=colors[good][cKDTree(v[good]).query(v[~good])[1]]
    # Periodic cylindrical UV coordinates for the arbitrary triangular surface; not ring geometry.
    U=(np.arctan2(v[:,0],-v[:,1])/(2*np.pi)+.5)%1
    V=np.clip(v[:,2]/2.025,0,1)
    uv=head.data.uv_layers.new(name="P321_periodic_projection")
    for poly in head.data.polygons:
        ids=[head.data.loops[k].vertex_index for k in poly.loop_indices];uu=U[ids].copy()
        if np.ptp(uu)>.5:uu[uu<.5]+=1
        for l,tu,i in zip(poly.loop_indices,uu,ids):uv.data[l].uv=(float(tu),float(V[i]))
    texdir=O/"textures";texdir.mkdir(exist_ok=True)
    S=4096;atlas=np.empty((S,S,3),np.uint8)
    base=np.column_stack([U,V]);tree=cKDTree(np.concatenate([base,base+[-1,0],base+[1,0]]))
    for j in range(0,S,64):
        budget();end=min(S,j+64);xx,yy=np.meshgrid((np.arange(S)+.5)/S,1-(np.arange(j,end)+.5)/S)
        dist,idx=tree.query(np.stack([xx,yy],axis=-1),k=3,workers=2)
        weight=1/np.maximum(dist,1e-5)**2;weight/=weight.sum(axis=-1,keepdims=True)
        atlas[j:end]=np.clip((colors[idx%len(v)]*weight[...,None]).sum(axis=2),0,255).astype(np.uint8)
    texpath=texdir/"skin_4096.png";Image.fromarray(atlas).save(texpath)
    tex=bpy.data.images.load(str(texpath));tex.pack()
    node=skin.node_tree.nodes.new("ShaderNodeTexImage");node.image=tex
    skin.node_tree.links.new(node.outputs["Color"],skin.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
    skin.node_tree.nodes.active=node
    stage("texture_projection",{"size":[S,S],"coverage":float(good.mean()),"method":"six-view Z-buffer normal^7 weighted projection, nearest UV samples","native_detail_restored":False})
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
    # Remove actual eye apertures from the continuous mesh; no protruding full globes on top of skin.
    white=mat("sclera",(.78,.76,.72),.27);iris=mat("iris blue grey",(.105,.20,.27),.32);black=mat("pupil",(.012,.012,.014),.34)
    lashmat=mat("lashes brows",(.085,.061,.045),.7)
    parts=[];lids={};eyes=[];lipobjs=[]
    eyeinfo=[]
    for side in ("L","R"):
        px,pz=measured["eye_"+side];py=depth(px,pz)
        eyeinfo.append((side,px,pz,py))
    mx,mz=measured["lip_center"];my=depth(mx,mz);mw=abs(measured["mouth_R"][0]-measured["mouth_L"][0])/2
    # Actual narrow neutral mouth aperture; source texture supplies lip colour on continuous face.
    bm=bmesh.new();bm.from_mesh(head.data)
    remove=[]
    for face in bm.faces:
        c=face.calc_center_median();xx,yy,zz=c
        if yy>-.08:continue
        for side,px,pz,py in eyeinfo:
            if ((xx-px)/.104)**2+((zz-pz)/.044)**2<1 and abs(yy-py)<.18:
                remove.append(face);break
        else:
            if ((xx-mx)/max(.04,mw*.78))**2+((zz-mz)/.014)**2<1 and abs(yy-my)<.15:remove.append(face)
    bmesh.ops.delete(bm,geom=remove,context="FACES")
    bm.to_mesh(head.data);bm.free();head.data.update()
    for side,px,pz,py in eyeinfo:
        rad=.115;ecy=py+.105
        eye=sphere("eyeball_"+side,(px,ecy,pz),(rad,rad,rad),white)
        ir=sphere("iris_"+side,(px,ecy-rad+.003,pz),(.046,.009,.046),iris)
        pu=sphere("pupil_"+side,(px,ecy-rad-.004,pz),(.021,.005,.021),black)
        for ob in (ir,pu):ob.parent=eye;ob.matrix_parent_inverse=eye.matrix_world.inverted()
        eyes.append(eye);parts.extend([eye,ir,pu])
        # Eyelid surface is a four-row curved patch from fixed outer socket to spherical inner rim.
        for upper in (True,False):
            vv=[];ff=[];closed=[]
            for j,t in enumerate(np.linspace(0,math.pi,39)):
                dx=.106*math.cos(t); inner=(.040 if upper else -.031)*math.sin(t)
                for k in range(5):
                    w=k/4
                    x=px+dx*(1+.19*w);z=pz+inner+((.035 if upper else -.026)*w)*math.sin(t)
                    sy=ecy-math.sqrt(max(.0001,rad**2-(x-px)**2-(z-pz)**2))
                    outer=depth(x,z)-.002
                    yy=(1-w)*sy+w*outer
                    vv.append((x,yy,z))
                    cz=pz+inner*w*.20+((.035 if upper else -.026)*w)*math.sin(t)
                    cy=ecy-math.sqrt(max(.0001,rad**2-(x-px)**2-(cz-pz)**2))-.002
                    closed.append((x,(1-w)*cy+w*outer,cz))
                    if j and k:ff.append(((j-1)*5+k-1,(j-1)*5+k,j*5+k,j*5+k-1))
            # Sample the local source skin instead of bright generic flesh.
            fc=refs[0];ix=int(np.clip(round(fc["cx"]+fc["ppu"]*px),0,fc["im"].shape[1]-1));iy=int(np.clip(round(fc["top"]+fc["ppu"]*(2-pz))-8,0,fc["im"].shape[0]-1))
            col=fc["im"][iy,ix]/255.;col=tuple((col**2.2).tolist())
            lidmat=mat("lid_skin_"+side+str(upper),col,.67)
            ob=mesh(("upper" if upper else "lower")+"_lid_"+side,vv,ff,lidmat)
            ob.shape_key_add(name="Basis");key=ob.shape_key_add(name="close")
            for q,co in zip(key.data,closed):q.co=co
            lids[ob.name]=key;parts.append(ob)
    oral=mat("oral mucosa",(.052,.009,.013),.7);enamel=mat("enamel",(.75,.71,.60),.4);tongue=mat("tongue",(.38,.10,.12),.6)
    cavity=sphere("oral_cavity",(mx,my+.105,mz-.02),(mw*.85,.115,.085),oral);parts.append(cavity)
    lower=[]
    for row in ("upper","lower"):
        for i in range(14):
            t=(i-6.5)/6.5;ob=sphere("tooth_"+row+str(i),(mx+t*mw*.73,my+.075+.09*t*t,mz+(.009 if row=="upper" else -.043)),(.013,.018,.021),enamel);parts.append(ob)
            if row=="lower":lower.append(ob)
    ob=sphere("tongue",(mx,my+.13,mz-.06),(mw*.65,.066,.018),tongue);parts.append(ob);lower.append(ob)
    stage("parts_candidate",{"objects":[ob.name for ob in parts],"socket_faces_removed":len(remove),"eyes":"recessed globes and spherical lid patches","lips":"continuous textured head with narrow real aperture","ear":"source-constrained surface; detailed inner anatomy still unverified"})
    # Separate hair reconstructed around actual target skull, never at fixed disconnected world coordinates.
    hair=[]
    hair_ref=np.asarray(Image.open(O/"native"/"hair_front.png").convert("RGB"))
    # Sample source hair from upper crown; use linearised source colours.
    hh,ww=hair_ref.shape[:2];sample=hair_ref[int(hh*.12):int(hh*.28),int(ww*.34):int(ww*.65)].reshape(-1,3)/255.
    base=np.median(sample,axis=0)**2.2
    hairm=[mat("ash_hair_"+str(i),tuple(np.clip(base*f,.005,.9)),.52) for i,f in enumerate((.70,.90,1.12,1.38))]
    def scalp(angle,z,off=.027):
        j=(angle%(2*math.pi))/(2*math.pi)*W; jj=int(j)%W;w=j-int(j)
        i=np.clip((z-zs[0])/(zs[-1]-zs[0])*(H-1),0,H-1.001);ii=int(i);q=i-ii
        p=(1-q)*((1-w)*grid[ii,jj]+w*grid[ii,(jj+1)%W])+q*((1-w)*grid[ii+1,jj]+w*grid[ii+1,(jj+1)%W])
        p=p.copy();p[:2]+=off*np.array([math.sin(angle),-math.cos(angle)]);p[2]+=off*.30
        return tuple(p)
    def hem(t):
        # front centre part exposes forehead, side hair covers temples, rear hair reaches nape.
        return 1.53-.38*(1-math.cos(t))/2-.10*abs(math.sin(t))
    capv=[];capf=[];N=128;K=33
    for i in range(K):
        t=i/(K-1)
        for j in range(N):
            ang=2*math.pi*j/N;z=1.98-(1.98-hem(ang))*t
            capv.append(scalp(ang,z,.035+.02*math.sin(math.pi*t)))
            if i:
                a0=(i-1)*N+j;b0=(i-1)*N+(j+1)%N;capf.append((a0,b0,b0+N,a0+N))
    capv.append((0,float(np.mean(grid[-1,:,1])),2.025))
    capf.extend((len(capv)-1,(j+1)%N,j) for j in range(N))
    cap=mesh("separate_scalp_hair_volume",capv,capf,hairm[1]);hair.append(cap)
    # Dense swept locks remain attached to scalp; centre part to each temple and back.
    for side in (-1,1):
        for i in range(54):
            dest=.16+(i+.5)/54*math.pi*.92
            pts=[]
            for t in np.linspace(0,1,33):
                ang=side*(.035+dest*t**.7);z=1.976-(1.976-hem(side*dest))*t
                pts.append(scalp(ang,z,.053+.017*math.sin(math.pi*t)))
            hair.append(tube("scalp_lock_"+str(side)+"_"+str(i),pts,[.006+.018*math.sin(math.pi*j/32)**.65 for j in range(33)],hairm[i%4],6))
        # Curved face-framing strands emerge from actual temple and run close to cheek.
        root=np.array(scalp(side*.92,1.57,.065));end=np.array(scalp(side*.83,.35,.12));end[2]=.26
        for i in range(6):
            pts=[]
            for t in np.linspace(0,1,40):
                p=(1-t)*root+t*end;p=p.copy();p[0]+=side*(.012*i+.045*math.sin(math.pi*t));p[1]-=.055*math.sin(math.pi*t);pts.append(tuple(p))
            hair.append(tube("face_lock_"+str(side)+"_"+str(i),pts,[.004+.012*(1-j/39)**.7 for j in range(40)],hairm[i%4],6))
    rear=np.array(scalp(math.pi,1.29,.09))
    # Rear braided bun, rooted in actual occipital surface.
    for strand in range(3):
        pts=[]
        for t in np.linspace(0,1,105):
            ph=t*math.pi*2;wav=t*math.pi*20+strand*2*math.pi/3;rad=.245+.032*math.cos(wav)
            pts.append(tuple(rear+np.array([rad*math.cos(ph),.07+.035*math.sin(wav),rad*math.sin(ph)])))
        hair.append(tube("rear_bun_braid_"+str(strand),pts,[.044]*105,hairm[strand+1]))
    silver=mat("silver ornament",(.48,.52,.55),.32);gem=mat("blue gem",(.03,.14,.35),.19);ribbonmat=mat("navy ribbon",(.014,.025,.085),.73)
    hair.append(sphere("ornament_center",tuple(rear+[0,.18,.05]),(.065,.025,.08),gem))
    for i in range(8):
        t=i*math.pi/4;hair.append(tube("ornament_branch_"+str(i),[tuple(rear+[0,.18,.05]),tuple(rear+[.10*math.cos(t),.19,.05+.10*math.sin(t)]),tuple(rear+[.15*math.cos(t),.16,.05+.15*math.sin(t)])],[.012,.010,.004],silver))
    ribbons=[]
    for side in (-1,1):
        pts=[(side*(.03+.17*t+.04*math.sin(2*math.pi*t)),rear[1]+.10+.06*math.sin(math.pi*t),rear[2]-.10-.95*t) for t in np.linspace(0,1,24)]
        vv=[];ff=[]
        for j,p in enumerate(pts):
            width=.07*(1-j/32);vv.extend([(p[0]-width,p[1],p[2]),(p[0]+width,p[1]+.025,p[2])])
            if j:ff.append((2*j-2,2*j-1,2*j+1,2*j))
        ob=mesh("ribbon_"+str(side),vv,ff,ribbonmat);hair.append(ob);ribbons.append(ob)
    armdata=bpy.data.armatures.new("HairSwayRig");arm=bpy.data.objects.new("HairSwayRig",armdata);sc.collection.objects.link(arm)
    bpy.ops.object.select_all(action="DESELECT");arm.select_set(True);bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode="EDIT")
    for i,ob in enumerate(ribbons):
        bone=armdata.edit_bones.new("Ribbon_"+str(i));bone.head=(0,rear[1]+.10,rear[2]-.10);bone.tail=(0,rear[1]+.10,rear[2]-1.05)
    bpy.ops.object.mode_set(mode="OBJECT")
    for i,ob in enumerate(ribbons):
        g=ob.vertex_groups.new(name="Ribbon_"+str(i))
        for vv in ob.data.vertices:g.add([vv.index],float(np.clip((rear[2]-.10-vv.co.z)/.95,0,1)),"REPLACE")
        mod=ob.modifiers.new("hair sway weights","ARMATURE");mod.object=arm
    stage("hair_candidate",{"objects":len(hair),"weighted_ribbon_bones":len(armdata.bones),"groom":"source-inspired geometry; strand silhouette, root/skin intersections and weights not certified"})
    # Source-coordinate motion candidates; independent mesh keys and lower jaw components.
    head.shape_key_add(name="Basis");keys={};partkeys={}
    specs={}
    for name,opening,spread,rounding,smile in [("A",.10,.01,0,0),("I",.035,.17,0,0),("U",.035,0,.25,0),("E",.07,.10,0,0),("O",.09,0,.16,0)]:
        specs[name]=(opening,spread,rounding,smile)
    for name,op,sp,ro,sm in [("joy",.025,.15,0,.07),("anger",.015,-.05,0,-.035),("sad",.015,0,0,-.055),("fun",.095,.18,0,.08)]:
        for suffix,factor in [("",.35),("_mid",.65),("_strong",1.)]:specs[name+suffix]=tuple(q*factor for q in (op,sp,ro,sm))
    for ob in lipobjs:ob.shape_key_add(name="Basis")
    for n,(op,sp,ro,sm) in specs.items():
        k=head.shape_key_add(name=n);keys[n]=k
        for i,vert in enumerate(head.data.vertices):
            px,py,pz=vert.co;dx=px-mx;dz=pz-mz
            front=np.clip((.05-py)/.4,0,1);local=math.exp(-(dx/(mw*1.2))**2-(dz/.17)**2)*front
            corner=math.exp(-((abs(dx)-mw)/.08)**2-(dz/.08)**2)*front
            k.data[i].co=vert.co+Vector((dx*(sp-ro)*local,-ro*.07*local,-op*local*(1 if dz<0 else .05)+sm*corner))
        partkeys[n]=[]
        for ob in lipobjs:
            k2=ob.shape_key_add(name=n)
            for i,vert in enumerate(ob.data.vertices):
                px,py,pz=vert.co;dx=px-mx
                k2.data[i].co=vert.co+Vector((dx*(sp-ro),-ro*.09,sm*abs(dx)/max(.01,mw)-(op if ob.name.startswith("lower") else -op*.15)*(1-min(1,abs(dx)/max(.01,mw))*.8)))
            partkeys[n].append(k2)
    # Save named action clips through NLA tracks on actual shape keys and lower teeth.
    def track(owner,prop,path,n,vals):
        owner.animation_data_create();act=bpy.data.actions.new(n+"_"+owner.name);owner.animation_data.action=act
        for frame,value in vals:
            setattr(prop,path,value);prop.keyframe_insert(data_path=path,frame=frame)
        owner.animation_data.action=None;tr=owner.animation_data.nla_tracks.new();tr.name=n;tr.strips.new(n,1,act);tr.mute=True
    for n,k in keys.items():
        track(head.data.shape_keys,k,"value",n,[(1,0),(8,1),(16,0)])
        for ob,k2 in zip(lipobjs,partkeys[n]):track(ob.data.shape_keys,k2,"value",n,[(1,0),(8,1),(16,0)])
    for ob in parts:
        if ob.name not in lids:continue
        k=lids[ob.name];side=ob.name[-1]
        for n in ["blink","wink_"+side]:track(ob.data.shape_keys,k,"value",n,[(1,0),(8,1),(16,0)])
    for eye in eyes:
        for n,rz in [("gaze_left",-.2),("gaze_right",.2)]:
            track(eye,eye,"rotation_euler",n,[(1,(0,0,0)),(8,(0,0,rz)),(16,(0,0,0))])
    homes={ob.name:ob.location.copy() for ob in lower}
    for n,(op,_,_,_) in specs.items():
        if op>.001:
            for ob in lower:track(ob,ob,"location",n,[(1,tuple(homes[ob.name])),(8,tuple(homes[ob.name]+Vector((0,0,-op*.8)))),(16,tuple(homes[ob.name]))])
    stage("motion_candidate",{"morphs":list(keys),"blink_wink_tracks":True,"gaze_tracks":True,"oral_motion":"lower teeth and tongue candidate translations","hair_bone_motion":"weights only; dynamic validation absent"})
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"INCOMPLETE.blend"),compress=True)
    sc.display.shading.color_type="TEXTURE"
    integrated=[]
    for c in refs:
        jpg,_=render("integrated_"+c["name"],c);integrated.append((jpg,c["name"]))
    panel(integrated,O/"integrated_review.jpg")
    actions=[]
    for n in list(keys)+["blink","wink_L","wink_R","gaze_left","gaze_right","joy_strong+A"]:
        for k in keys.values():k.value=0
        for ks in partkeys.values():
            for k in ks:k.value=0
        for k in lids.values():k.value=0
        for eye in eyes:eye.rotation_euler=(0,0,0)
        for ob in lower:ob.location=homes[ob.name]
        chosen=n.split("+")
        for ch in chosen:
            if ch in keys:
                keys[ch].value=1 if len(chosen)==1 else .5
                for k in partkeys[ch]:k.value=keys[ch].value
        if n in ("blink","wink_L","wink_R"):
            for name,k in lids.items():k.value=float(n=="blink" or n.endswith(name[-1]))
        if n.startswith("gaze"):
            for eye in eyes:eye.rotation_euler.z=.2 if n.endswith("right") else -.2
        op=sum(specs.get(ch,(0,0,0,0))[0] for ch in chosen)/len(chosen)
        for ob in lower:ob.location.z-=op*.8
        bpy.context.view_layer.update();jpg,_=render("action_"+n.replace("+","_"),refs[0]);actions.append((jpg,n))
        panel(actions,O/"action_review.jpg",cols=6,cell=240)
    for k in list(keys.values())+list(lids.values())+[k for ks in partkeys.values() for k in ks]:k.value=0
    for ob in lower:ob.location=homes[ob.name]
    for eye in eyes:eye.rotation_euler=(0,0,0)
    stage("action_render",{"poses":len(actions),"full_combinations_tested":False})
    # Actual GLB export and import. No publish permission or registry changes.
    bpy.ops.object.select_all(action="DESELECT")
    for ob in sc.objects:
        if ob.type in ("MESH","ARMATURE"):ob.select_set(True)
    bpy.context.view_layer.objects.active=head
    for ob in sc.objects:
        for owner in (ob,ob.data.shape_keys if ob.type=="MESH" else None):
            if owner and owner.animation_data:
                for tr in owner.animation_data.nla_tracks:tr.mute=False
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"INCOMPLETE.blend"),compress=True)
    gp=O/"INCOMPLETE.glb"
    check("FINISHED" in bpy.ops.export_scene.gltf(filepath=str(gp),export_format="GLB",use_selection=True,export_morph=True,export_animation_mode="NLA_TRACKS"),"GLB export failed")
    stage("glb_export",{"bytes":gp.stat().st_size,"sha256":sha(gp)})
    bpy.ops.wm.read_factory_settings(use_empty=True)
    check("FINISHED" in bpy.ops.import_scene.gltf(filepath=str(gp)),"GLB import failed")
    objs=[ob for ob in bpy.context.scene.objects if ob.type=="MESH"]
    check(len(objs)>1 and any(ob.data.shape_keys for ob in objs),"missing imported meshes or shape keys")
    stage("glb_reimport",{"mesh_count":len(objs),"actions":len(bpy.data.actions)})
    a["quality_gates"]={"native_resolution":not a["review_only"],"calibration_certified":False,"real_render_iou_90":all(q["iou"]>=.9 for q in measure),
       "real_render_boundary_f1_90":all(q["boundary_f1_2_native_px"]>=.9 for q in measure),"feature_match_independent":False,"anatomy_and_collision":False,
       "full_action_combinations":False,"p245_method_verified":False,"visual_review":False}
    reg["failed_gates"]=[n for n,ok in a["quality_gates"].items() if not ok]
    reg["cause"]="native detail below formal threshold; estimated calibration/anatomy; exact P245 source unavailable; independent action and visual validation not complete"
    a.update(status="processing_complete_quality_incomplete",quality_pass=False,releaseApproved=False,experiment="P322",source_only=True,prior_glb_imported=False)
    save()
try:
    main()
except Exception as e:
    a.update(status="failure",error=str(e),quality_pass=False,releaseApproved=False)
    reg["failure"]=str(e);save();traceback.print_exc()
    raise
