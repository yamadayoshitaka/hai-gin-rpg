"""P321: six-view signed-distance surface inside Blender; never imports donor meshes.
Reimplements documented P235 projection principles; exact P245 build source unavailable.
All anatomy and camera estimates are experimental; no release path."""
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
def save():
    a["elapsed_blender_s"]=round(time.monotonic()-start,2)
    A.write_text(json.dumps(a,indent=2,ensure_ascii=False))
    R.write_text(json.dumps(reg,indent=2,ensure_ascii=False))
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
             method="six calibrated-candidate signed-distance volumes + marching cubes + localized anatomy + visibility-weighted multi-view UV; no horizontal head rings",
             p245_exact_code_recovered=False)
    a["limitations"]=["P245 original generation scripts inaccessible; P235 algorithm descriptions reused, not exact reproduction",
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
    measured={"eye_L":front(432,404),"eye_R":front(459,404),"nose_tip":front(446,428),
              "nose_bridge":front(446,410),"lip_center":front(446,444),"mouth_L":front(430,443),
              "mouth_R":front(463,443),"chin":front(446,467),"ear_L":front(404,417),"ear_R":front(487,417),
              "neck_L":front(422,478),"neck_R":front(469,478)}
    a["features"]={"method":"manual source pixel landmarks; approximate, not automated or certified","front":measured,
       "left_profile_source_px":{"nose_tip":[625,425],"chin":[651,453],"ear":[678,410]},
       "right_profile_source_px":{"nose_tip":[958,425],"chin":[935,455],"ear":[905,410]}}
    stage("feature_measurement")
    step=.018
    x=np.arange(-1.18,1.19,step,dtype=np.float32);y=x.copy();z=np.arange(-.06,2.08,step,dtype=np.float32)
    dims=(len(z),len(y),len(x));field=np.full(dims,100,dtype=np.float32)
    for c in refs:
        u=c["cx"]+c["ppu"]*(c["right"][0]*x[None,:]+c["right"][1]*y[:,None])
        vv=c["top"]+c["ppu"]*(2-z[:,None,None])
        d=ndi.map_coordinates(c["sdf"],[np.broadcast_to(vv,dims),np.broadcast_to(u,dims)],order=1,mode="constant",cval=-50,prefilter=False)/c["ppu"]
        np.minimum(field,d,out=field)
    field=np.minimum(field,z[:,None,None]-.006)
    field=np.minimum(field,2.015-z[:,None,None])
    def surf(field,sigma,offset):
        F=ndi.gaussian_filter(field,sigma)+offset
        F[[0,-1],:,:]=-1;F[:,[0,-1],:]=-1;F[:,:,[0,-1]]=-1
        v,faces,n,_=marching_cubes(F,0,spacing=(step,step,step),allow_degenerate=False)
        v=v[:,[2,1,0]]+np.array([x[0],y[0],z[0]])
        faces=faces[:,::-1].copy()
        return v,faces
    def project(v,faces,c):
        h,w=c["mask"].shape
        uv=np.rint(np.stack([c["cx"]+c["ppu"]*(v@c["right"]),c["top"]+c["ppu"]*(2-v[:,2])],axis=1)).astype(int)
        im=Image.new("1",(w,h));d=ImageDraw.Draw(im)
        for q in uv[faces]:d.polygon([tuple(t) for t in q],fill=1)
        m=np.asarray(im,dtype=bool);r=c["mask"];inter=np.count_nonzero(m&r)
        return float(inter/max(1,np.count_nonzero(m|r)))
    best=None
    for sigma,offset in [(1.,0),(1.5,.012),(1.0,.022),(2.,.008)]:
        budget();v,faces=surf(field,sigma,offset)
        scores=[project(v,faces,c) for c in refs]
        score=(min(scores),sum(scores))
        entry={"sigma":sigma,"offset":offset,"projected_iou":dict(zip([c["name"] for c in refs],scores)),"accepted":best is None or score>best[0]}
        reg["attempts"].append(entry);save()
        if entry["accepted"]:best=(score,v,faces)
    _,v,faces=best
    # Reconstruct frontal orbital and mouth relief locally on continuous surface.
    def depth(px,pz):
        d=np.abs(v[:,0]-px)+np.abs(v[:,2]-pz)
        ids=np.argsort(d)[:150]
        return float(np.min(v[ids,1]))
    for name,dx,dz,amp in [("eye_L",.16,.10,.045),("eye_R",.16,.10,.045),("nose_bridge",.09,.19,-.04),("lip_center",.19,.07,-.032)]:
        px,pz=measured[name];py=depth(px,pz)
        w=np.exp(-((v[:,0]-px)/dx)**2-((v[:,2]-pz)/dz)**2)*np.clip((.05-v[:,1])/.35,0,1)
        v[:,1]+=amp*w
    skin=mat("skin",(.48,.33,.27),.7)
    head=mesh("Lucia_P321_New_SignedDistance_Head",v.tolist(),faces.tolist(),skin)
    bm=bmesh.new();bm.from_mesh(head.data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bad=sum(not e.is_manifold for e in bm.edges);bm.to_mesh(head.data);bm.free();head.data.update()
    # Vertex normals + visibility Z-buffer as documented in P235 (no ring mesh).
    v=np.array([tuple(t.co) for t in head.data.vertices]);norm=np.array([tuple(t.normal) for t in head.data.vertices])
    stage("head_geometry",{"vertices":len(v),"faces":len(head.data.polygons),"nonmanifold_edges":bad,"retopology":"continuous triangular isosurface, not certified facial edge loops"})
    bpy.ops.wm.save_as_mainfile(filepath=str(O/"head_checkpoint.blend"))
    acc=np.zeros((len(v),3));ws=np.zeros(len(v))
    for c in refs:
        h,w=c["mask"].shape;u=c["cx"]+c["ppu"]*(v@c["right"]);q=c["top"]+c["ppu"]*(2-v[:,2])
        ix=np.clip(np.rint(u).astype(int),0,w-1);iy=np.clip(np.rint(q).astype(int),0,h-1)
        valid=(u>=0)&(u<w)&(q>=0)&(q<h)&c["mask"][iy,ix]
        d=v@c["cam"];zb=np.full(h*w,-100.);np.maximum.at(zb,(iy*w+ix)[valid],d[valid]);zb=ndi.maximum_filter(zb.reshape(h,w),size=3)
        weight=np.maximum(norm@c["cam"],0)**7*valid*(d>=zb[iy,ix]-.08)*np.minimum(1,ndi.distance_transform_edt(c["mask"])[iy,ix]/3)
        if c["name"]=="front":weight*=2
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
    sc.display.shading.light="STUDIO";sc.display.shading.color_type="MATERIAL";sc.display.shading.show_shadows=False;sc.display.shading.show_cavity=False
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
    # Measured parts: actual depth inferred from the new hull; no donor facial mesh.
    white=mat("sclera",(.78,.76,.72),.27);iris=mat("iris blue grey",(.105,.20,.27),.32);black=mat("pupil",(.012,.012,.014),.34)
    lipmat=mat("lip",(.46,.22,.19),.53);lashmat=mat("lashes brows",(.085,.061,.045),.7)
    parts=[];lids={};eyes=[];lipobjs=[]
    for side in ("L","R"):
        px,pz=measured["eye_"+side];py=depth(px,pz);rad=.125
        eye=sphere("eyeball_"+side,(px,py+.073,pz),(rad,rad,rad),white)
        # Iris and pupil are independent child meshes; eye rotation moves them.
        ir=sphere("iris_"+side,(px,py-.044,pz),(.056,.018,.056),iris)
        pu=sphere("pupil_"+side,(px,py-.059,pz),(.026,.009,.026),black)
        for ob in (ir,pu):ob.parent=eye;ob.matrix_parent_inverse=eye.matrix_world.inverted()
        eyes.append(eye);parts.extend([eye,ir,pu])
        for upper in (True,False):
            pts=[]
            for j in range(25):
                t=math.pi*j/24;dx=.143*math.cos(t);dz=(.055 if upper else -.035)*math.sin(t)
                pts.append((px+dx,py-.042+.035*(abs(dx)/.143)**2,pz+dz))
            ob=tube(("upper" if upper else "lower")+"_lid_"+side,pts,[.015]*25,skin)
            # Use a uniform local skin material rather than unassigned head UV.
            lidmat=mat("lid_skin_"+side+str(upper),(.49,.34,.28),.67);ob.data.materials[0]=lidmat
            ob.shape_key_add(name="Basis");key=ob.shape_key_add(name="close")
            for vv,basev in zip(key.data,ob.data.vertices):
                vv.co.z=pz+(basev.co.z-pz)*.1
            lids[ob.name]=key;parts.append(ob)
            if upper:
                for j in range(3,23,3):
                    p0=Vector(pts[j]);parts.append(tube("lash_"+side+str(j),[p0,p0+Vector((.006,-.02,.018)),p0+Vector((.01,-.035,.026))],[.004,.003,.001],lashmat,6))
        pts=[(px+.14*math.cos(t),py-.015,pz+.12+.034*math.sin(t)) for t in np.linspace(.1,math.pi-.1,20)]
        parts.append(tube("brow_"+side,pts,[.012]*len(pts),lashmat))
    mx,mz=measured["lip_center"];my=depth(mx,mz);mw=abs(measured["mouth_R"][0]-measured["mouth_L"][0])/2
    for upper in (True,False):
        pts=[(mx+mw*t,my-.026-.015*(1-t*t),mz+(.020 if upper else -.024)*(1-t*t)) for t in np.linspace(-1,1,31)]
        ob=tube(("upper" if upper else "lower")+"_lip",pts,[.008+.014*(1-t*t) for t in np.linspace(-1,1,31)],lipmat)
        lipobjs.append(ob);parts.append(ob)
    oral=mat("oral mucosa",(.10,.015,.018),.7);enamel=mat("enamel",(.75,.71,.60),.4);tongue=mat("tongue",(.38,.10,.12),.6)
    cavity=sphere("oral_cavity",(mx,my+.075,mz-.025),(mw*.86,.10,.08),oral);parts.append(cavity)
    lower=[]
    for row in ("upper","lower"):
        for i in range(14):
            t=(i-6.5)/6.5;ob=sphere("tooth_"+row+str(i),(mx+t*mw*.76,my+.035+.105*t*t,mz+(.014 if row=="upper" else -.043)),
                            (.014,.022,.025 if row=="upper" else .021),enamel);parts.append(ob)
            if row=="lower":lower.append(ob)
    ob=sphere("tongue",(mx,my+.085,mz-.062),(mw*.65,.08,.022),tongue);parts.append(ob);lower.append(ob)
    stage("parts_candidate",{"objects":[ob.name for ob in parts],"ears":"retained within six-view head, separate ear topology not certified","oral":"inferred; lip seal and collision not certified","eye_socket_opening":"not certified"})
    # Hair from observed ash-blonde centre part, braided rear bun, two front strands, ornament and navy ribbons.
    hair=[];hairm=[mat("ash_hair_"+str(i),c,.53) for i,c in enumerate([(.30,.23,.18),(.42,.34,.27),(.53,.45,.37),(.64,.55,.46)])]
    # Surface-following individual swept strands, no single helmet mesh.
    for side in (-1,1):
        for i in range(28):
            theta=(i+.5)/28*math.pi*.92
            pts=[]
            for t in np.linspace(0,1,25):
                angle=side*(.08+theta*t)
                zz=2.025-.48*t-.14*math.sin(math.pi*t)
                rr=.13+.52*math.sin(math.pi*t*.64)
                pts.append((rr*math.sin(angle),-.10-rr*math.cos(angle)+.43*t,zz))
            hair.append(tube("swept_lock_"+str(side)+"_"+str(i),pts,[.018+.017*math.sin(math.pi*j/24) for j in range(25)],hairm[i%4]))
        for i in range(5):
            pts=[(side*(.26+.014*i+.20*t),-.48+.07*t,1.82-1.48*t+.07*math.sin(math.pi*t)) for t in np.linspace(0,1,32)]
            hair.append(tube("face_strand_"+str(side)+"_"+str(i),pts,[.020*(1-j/35)+.003 for j in range(32)],hairm[(i+1)%4]))
        for strand in range(3):
            pts=[]
            for t in np.linspace(0,1,60):
                ph=t*math.pi*10+strand*2*math.pi/3
                pts.append((side*(.51-.36*t)+.043*math.cos(ph),-.10+.76*t+.04*math.sin(ph),1.69-.31*t+.05*math.sin(ph)))
            hair.append(tube("side_braid_"+str(side)+"_"+str(strand),pts,[.047]*60,hairm[strand+1]))
    for strand in range(3):
        pts=[]
        for t in np.linspace(0,1,85):
            ph=t*math.pi*2;wav=t*math.pi*20+strand*2*math.pi/3
            rad=.29+.040*math.cos(wav)
            pts.append((rad*math.cos(ph),.63+.043*math.sin(wav),1.31+rad*math.sin(ph)))
        hair.append(tube("rear_bun_braid_"+str(strand),pts,[.053]*85,hairm[strand+1]))
    silver=mat("silver ornament",(.48,.52,.55),.32);gem=mat("blue gem",(.03,.14,.35),.19);ribbonmat=mat("navy ribbon",(.014,.025,.085),.73)
    hair.append(sphere("ornament_center",(0,.78,1.52),(.08,.035,.10),gem))
    for i in range(8):
        t=i*math.pi/4;hair.append(tube("ornament_branch_"+str(i),[(0,.78,1.52),(.11*math.cos(t),.80,1.52+.11*math.sin(t)),(.18*math.cos(t),.76,1.52+.18*math.sin(t))],[.012,.010,.004],silver))
    ribbons=[]
    for side in (-1,1):
        pts=[(side*(.03+.17*t+.04*math.sin(2*math.pi*t)),.70+.06*math.sin(math.pi*t),1.37-.95*t) for t in np.linspace(0,1,24)]
        vv=[];ff=[]
        for j,p in enumerate(pts):
            width=.07*(1-j/32);vv.extend([(p[0]-width,p[1],p[2]),(p[0]+width,p[1]+.025,p[2])])
            if j:ff.append((2*j-2,2*j-1,2*j+1,2*j))
        ob=mesh("ribbon_"+str(side),vv,ff,ribbonmat);hair.append(ob);ribbons.append(ob)
    armdata=bpy.data.armatures.new("HairSwayRig");arm=bpy.data.objects.new("HairSwayRig",armdata);sc.collection.objects.link(arm)
    bpy.ops.object.select_all(action="DESELECT");arm.select_set(True);bpy.context.view_layer.objects.active=arm;bpy.ops.object.mode_set(mode="EDIT")
    for i,ob in enumerate(ribbons):
        bone=armdata.edit_bones.new("Ribbon_"+str(i));bone.head=(0,.70,1.37);bone.tail=(0,.70,.42)
    bpy.ops.object.mode_set(mode="OBJECT")
    for i,ob in enumerate(ribbons):
        g=ob.vertex_groups.new(name="Ribbon_"+str(i))
        for vv in ob.data.vertices:g.add([vv.index],float(np.clip((1.37-vv.co.z)/.95,0,1)),"REPLACE")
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
    reg["cause"]="insufficient native detail, estimated calibration/anatomy, exact P245 source unavailable, comprehensive rig and visual verification not complete"
    a.update(status="processing_complete_quality_incomplete",quality_pass=False,releaseApproved=False)
    save()
try:
    main()
except Exception as e:
    a.update(status="failure",error=str(e),quality_pass=False,releaseApproved=False)
    reg["failure"]=str(e);save();traceback.print_exc()
    raise
