"""P274 full provisional Iris integration, using own P273 head only.
All 3D geometry, morphs and GLB export are executed inside Blender.
Source estimates are not quality approval."""
import sys,math,json,hashlib,zipfile
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import gaussian_filter
from PIL import Image
import bpy,bmesh
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
from p232_anatomy import material,mesh as make_mesh,build_teeth
root=Path(sys.argv[sys.argv.index("--")+1]);out=root/"review274";out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str((root/"review273/iris_P273_NEUTRAL_REVIEW.blend").resolve()))
head=next(o for o in bpy.data.objects if o.type=="MESH" and "neutral" in o.name.lower())
head.name="Iris_head_source_aligned"
scale=.00070
im=Image.open(root/"bald.webp").convert("RGB");front=np.asarray(im.crop((0,0,512,512))).copy()
f=front.astype(float);mask=(f[:,:,0]-f[:,:,2]>12)&(f[:,:,0]-f[:,:,1]>5)
mask[:3]=False;mask[-3:]=False;mask[:,:3]=False;mask[:,-3:]=False
top=int(np.flatnonzero(mask.sum(1)>15)[0]);cx=float(np.median(np.where(mask[top+10:top+65])[1]))
levels_end=404.
def pix(v):
    return np.column_stack((v[:,0]/scale+cx,top+levels_end-v[:,2]/scale))
def world(x,y,d):
    return np.array([(x-cx)*scale,d,(top+levels_end-y)*scale])
land=json.loads((root/"landmarks.json").read_text())
p=np.array(land["01_bald/0"]["landmarks"])[:468]
V=np.array([tuple(v.co) for v in head.data.vertices])
P=pix(V)
front_idx=np.flatnonzero(V[:,1]<0);tree=cKDTree(P[front_idx])
def surf(x,y):
    dist,idx=tree.query([x,y],k=5)
    ww=1/np.maximum(dist,.7)**2
    return float(np.dot(V[front_idx[idx],1],ww)/ww.sum())
# Source correspondence and seam removal: front facial feature region uses only
# its own exact projection, never unregistered oblique eyes/mouth.
def rgblinear(c):
    c=np.clip(np.asarray(c,dtype=float)/255,0,1)
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)
oldcol=head.data.color_attributes.get("SourceRGB")
old=np.array([tuple(c.color) for c in oldcol.data]) if oldcol else np.tile([.55,.34,.26,1.],(len(V),1))
px=np.clip(np.rint(P[:,0]).astype(int),0,511);py=np.clip(np.rint(P[:,1]).astype(int),0,511)
# Correct central feature positions to exact source projection. Feather only in
# outer cheeks/forehead; no double image in eye/nose/lip region.
ex=(P[:,0]-p[1,0])/max(1,(p[454,0]-p[234,0])*.58)
ez=(P[:,1]-(p[10,1]+p[152,1])*.5)/max(1,(p[152,1]-p[10,1])*.63)
w=np.clip((1.4-np.sqrt(ex**2+ez**2))/.30,0,1)
w*=np.clip(-V[:,1]/.025,0,1);w*=mask[py,px]
old[:,:3]=(1-w[:,None])*old[:,:3]+w[:,None]*rgblinear(front[py,px])
if oldcol:
    oldcol.data.foreach_set("color",old.astype(np.float32).ravel())
# Stable correspondence: align expression sheets in 2D using similarity fit.
anchors=np.array([168,6,197,195,4,1,2,33,263,133,362])
def align(q,ref):
    a=q[anchors,:2];b=ref[anchors,:2]
    ac=a.mean(0);bc=b.mean(0);aa=a-ac;bb=b-bc
    u,s,vt=np.linalg.svd(aa.T@bb);rot=u@vt
    if np.linalg.det(rot)<0:u[:,-1]*=-1;rot=u@vt
    sc=np.sum((aa@rot)*bb)/max(1e-9,np.sum(aa*aa))
    out=q.copy();out[:,:2]=(q[:,:2]-ac)@rot*sc+bc
    out[:,2]=q[:,2]*sc
    return out,float(np.sqrt(np.mean(np.sum((out[anchors,:2]-b)**2,axis=1))))
neutral=np.array(land["04_expression/neutral"]["landmarks"])[:468]
neutral,neutral_err=align(neutral,p)
names=["joy","joy_mid","joy_strong","anger","anger_mid","anger_strong","sad","sad_mid","sad_strong","fun","fun_mid","fun_strong","blink","look_left","look_right","look_up","look_down","brow_up","brow_down","A","I","U","E","O"]
poses={};errors={};used=[];skipped=[]
for name in names:
    group="05_viseme" if name in "AIUEO" and len(name)==1 else "04_expression"
    key=group+"/"+name;r=land.get(key,{})
    if not r.get("detected"):
        skipped.append(key);continue
    q=np.array(r["landmarks"])[:468]
    q,err=align(q,neutral)
    # Relative motion from the corresponding neutral portrait, not substitution
    # of the expression portrait as a different face.
    d=q-neutral
    d[:,2]-=np.median(d[anchors,2])
    d[:,:2]=np.clip(d[:,:2],-45,45);d[:,2]=np.clip(d[:,2],-20,20)
    poses[name]=d;errors[name]=err;used.append(key)
if land.get("05_viseme/neutral",{}).get("detected"):
    vn,_=align(np.array(land["05_viseme/neutral"]["landmarks"])[:468],neutral)
    for name in "AIUEO":
        if name not in poses:continue
        q,_=align(np.array(land["05_viseme/"+name]["landmarks"])[:468],vn)
        d=q-vn;d[:,2]-=np.median(d[anchors,2])
        d[:,:2]=np.clip(d[:,:2],-45,45);d[:,2]=np.clip(d[:,2],-20,20);poses[name]=d
# One-eye closure derived from the observed blink by side, not a separate image.
for name,sign in [("blink_L",-1),("blink_R",1)]:
    if "blink" in poses:
        d=poses["blink"].copy();t=np.clip((p[:,0]-p[1,0])*sign/18,0,1);d*=t[:,None];poses[name]=d
fields={}
for name,d in poses.items():
    fields[name]=RBFInterpolator(p[:,:2],d,neighbors=48,smoothing=14,kernel="thin_plate_spline")
def displacement(name,coords):
    pp=pix(coords);d=fields[name](pp)
    x=(pp[:,0]-p[1,0])/max(1,(p[454,0]-p[234,0])*.59)
    z=(pp[:,1]-(p[10,1]+p[152,1])*.5)/max(1,(p[152,1]-p[10,1])*.70)
    ww=np.clip((1.4-np.sqrt(x*x+z*z))/.4,0,1)
    ww*=np.clip(-coords[:,1]/.022,0,1)
    # Detector depth is an estimate; avoid amplifying it as a measured movement.
    return np.column_stack((d[:,0]*scale,d[:,2]*scale*.22,-d[:,1]*scale))*ww[:,None]
def addkeys(ob,coords,custom=None):
    if not ob.data.shape_keys:ob.shape_key_add(name="Basis")
    for name in poses:
        target=custom(name,coords) if custom else coords+displacement(name,coords)
        key=ob.shape_key_add(name=name)
        key.data.foreach_set("co",np.asarray(target,dtype=np.float32).ravel())
# Aperture cuts in actual surface; preserve head boundary indices.
eyes=[("L",[33,7,163,144,145,153,154,155,133,173,157,158,159,160,161,246]),
      ("R",[362,382,381,380,374,373,390,249,263,466,388,387,386,385,384,398])]
mouth_inner=[78,191,80,81,82,13,312,311,310,415,308,324,318,402,317,14,87,178,88,95]
mouth_outer=[61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146]
specs={}
for lab,ids in eyes:
    a=p[ids,:2];lo=a.min(0);hi=a.max(0);specs["eye_"+lab]=(ids,(lo+hi)/2,(hi-lo)/2+np.array([5.,6.]))
a=p[mouth_outer,:2];lo=a.min(0);hi=a.max(0);specs["mouth"]=(mouth_inner,(lo+hi)/2,(hi-lo)/2+np.array([6.,8.]))
faces=[tuple(poly.vertices) for poly in head.data.polygons];remove={k:[] for k in specs};keep=[]
for face in faces:
    ids=np.array(face);c=P[ids].mean(0)
    k0=None
    if V[ids,1].mean()<0:
        for k,(_,center,rad) in specs.items():
            if np.sum(((c-center)/rad)**2)<1:k0=k;break
    if k0:remove[k0].append(face)
    else:keep.append(face)
def loop_for(fs,center):
    counts={}
    for f in fs:
        for a,b in zip(f,f[1:]+f[:1]):
            e=tuple(sorted((a,b)));counts[e]=counts.get(e,0)+1
    edges=[e for e,n in counts.items() if n==1]
    adj={}
    for a,b in edges:adj.setdefault(a,[]).append(b);adj.setdefault(b,[]).append(a)
    if not adj or any(len(v)!=2 for v in adj.values()):raise RuntimeError("invalid aperture boundary")
    start=min(adj);loop=[start];prev=None;cur=start
    while True:
        nxt=next(x for x in adj[cur] if x!=prev)
        if nxt==start:break
        if nxt in loop:raise RuntimeError("non-simple aperture")
        loop.append(nxt);prev,cur=cur,nxt
    if len(loop)!=len(adj):raise RuntimeError("multiple aperture boundaries")
    return np.array(loop)
loops={k:loop_for(fs,specs[k][1]) for k,fs in remove.items()}
# Rebuild cut head with source color unchanged for retained vertices.
oldmesh=head.data;new=bpy.data.meshes.new("Iris_head_apertures")
new.from_pydata(V.tolist(),[],keep);new.update();head.data=new
for m in oldmesh.materials:new.materials.append(m)
col=new.color_attributes.new(name="SourceRGB",type="FLOAT_COLOR",domain="POINT")
col.data.foreach_set("color",old.astype(np.float32).ravel());new.color_attributes.active_color=col
for f in new.polygons:f.use_smooth=True
addkeys(head,V)
skin=material("Iris_lid_skin",(.55,.34,.27),.48)
white=material("Iris_sclera",(.73,.69,.63),.22)
iris=material("Iris_brown_iris",(.16,.085,.037),.27)
black=material("Iris_pupil",(.008,.005,.004),.20)
enamel=material("Iris_enamel",(.72,.66,.56),.23)
gum=material("Iris_gum",(.38,.09,.10),.47)
cavitymat=material("Iris_oral_cavity",(.035,.005,.009),.72)
tonguemat=material("Iris_tongue",(.38,.085,.10),.50)
hairmat=material("Iris_hair_source",(.48,.34,.21),.39)
def ellipsoid(name,center,radii,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40,ring_count=24,location=center)
    o=bpy.context.object;o.name=name;o.scale=radii;o.data.materials.append(mat)
    for f in o.data.polygons:f.use_smooth=True
    return o
def colmat(ob,colors):
    m=ob.data;attr=m.color_attributes.new(name="SourceRGB",type="FLOAT_COLOR",domain="POINT")
    attr.data.foreach_set("color",np.asarray(colors,dtype=np.float32).ravel());m.color_attributes.active_color=attr
    ma=bpy.data.materials.new(ob.name+"_color");ma.use_nodes=True
    bs=ma.node_tree.nodes.get("Principled BSDF");vc=ma.node_tree.nodes.new("ShaderNodeVertexColor");vc.layer_name=attr.name
    ma.node_tree.links.new(vc.outputs["Color"],bs.inputs["Base Color"]);bs.inputs["Roughness"].default_value=.45
    m.materials.clear();m.materials.append(ma)
# Ring surface joins exact outer head-hole vertices, creates inner anatomical rim.
patches=[];globes=[];ap_audit={}
for k,(ids,center,rad) in specs.items():
    loop=loops[k];outer=V[loop];pp=P[loop];theta=np.arctan2((pp[:,1]-center[1])/rad[1],(pp[:,0]-center[0])/rad[0])
    M=len(loop);nr=7;faceidx=np.array(ids);iseye=k.startswith("eye")
    opening=p[faceidx,:2];innercenter=opening.mean(0)
    half=(opening.max(0)-opening.min(0))/2
    if iseye:
        radius=float(max(half[0]*scale*1.32,.012))
        xc,zc=world(*innercenter,0)[[0,2]]
        rimy=surf(*innercenter)
        eyec=np.array([xc,rimy+radius*.75,zc])
        globe=ellipsoid("eyeball_"+k,eyec,(radius,radius,radius),white)
        # Curved iris and pupil sit on front surface of globe, parented with world transform preserved.
        for label,rr,mat,off in [("iris",radius*.37,iris,.00011),("pupil",radius*.15,black,.00019)]:
            vs=[(0,-radius-off,0)];fs=[];N=48
            for j in range(1,7):
                r0=rr*j/6
                for i in range(N):
                    t=2*math.pi*i/N;vs.append((r0*math.cos(t),-math.sqrt((radius+off)**2-r0*r0),r0*math.sin(t)))
            for i in range(N):fs.append((0,1+i,1+(i+1)%N))
            for j in range(5):
                st=1+j*N
                for i in range(N):fs.append((st+i,st+i+N,st+(i+1)%N+N,st+(i+1)%N))
            part=make_mesh(label+"_"+k,vs,fs,mat);part.parent=globe
            # The globe has object scale applied below, so child units stay metres.
        # Apply globe scale while preserving child world positions in local metres.
        globe.scale=(1,1,1)
        for vert in globe.data.vertices:vert.co*=radius
        globes.append(globe)
    def rim(name):
        xy=opening.copy()
        if name in poses:xy+=poses[name][faceidx,:2]
        c=xy.mean(0);hw=(xy.max(0)-xy.min(0))/2
        hw[0]=max(hw[0],1.)
        hw[1]=max(hw[1],.14 if iseye else .08)
        if iseye and (name=="blink" or name=="blink_"+k[-1]):hw[1]=.14
        x=c[0]+hw[0]*np.cos(theta);z=c[1]+hw[1]*np.sin(theta)
        xy=np.column_stack((x,z));coords=np.array([world(x0,z0,surf(x0,z0)) for x0,z0 in xy])
        if iseye:
            dx=coords[:,0]-eyec[0];dz=coords[:,2]-eyec[2]
            coords[:,1]=eyec[1]-np.sqrt(np.maximum(radius**2-dx*dx-dz*dz,(radius*.15)**2))-.00045
        else:
            coords[:,1]-=.0011
        return coords
    def ring(name=None):
        outer2=outer if name is None else outer+displacement(name,outer)
        inn=rim(name)
        return np.concatenate([(1-t)*outer2+t*inn for t in np.linspace(0,1,nr)])
    vv=ring();ff=[]
    for j in range(nr-1):
        for i in range(M):ff.append((j*M+i,j*M+(i+1)%M,(j+1)*M+(i+1)%M,(j+1)*M+i))
    ob=make_mesh("Iris_"+("eyelid_ring_" + k[-1] if iseye else "lip_ring"),vv.tolist(),ff,skin)
    colors=[]
    for j,t in enumerate(np.linspace(0,1,nr)):
        base=old[loop,:3]
        if iseye:
            tint=rgblinear(np.array([192,135,112]));mix=.30*t
        else:
            tint=rgblinear(np.array([185,91,91]));mix=.80*max(0,(t-.25)/.75)
        colors.extend(np.c_[base*(1-mix)+tint*mix,np.ones(M)].tolist())
    colmat(ob,colors)
    addkeys(ob,vv,lambda name,coords:ring(name))
    patches.append(ob);ap_audit[k]={"removed_faces":len(remove[k]),"boundary_vertices":int(M),"outer_seam_gap_m":float(np.max(np.linalg.norm(vv[:M]-V[loop],axis=1)))}
# Oral components are anatomically estimated from measured mouth extent.
mc=specs["mouth"][1];my=surf(*mc);mw=(p[mouth_outer,0].max()-p[mouth_outer,0].min())*scale
mp0=world(*mc,my)
cavity=ellipsoid("oral_cavity",mp0+np.array([0,.020,-.003]),(mw*.55,.026,.018),cavitymat)
dims=[(.0064,.0055,.0085),(.0053,.0055,.0075),(.006,.0065,.0085),(.0065,.007,.0065),(.0066,.0075,.0065),(.0085,.009,.0065),(.0082,.009,.006)]
ratio=max(.7,min(1.25,mw/.042));dims=[tuple(x*ratio for x in d) for d in dims]
uc=(mp0[0],my+.024)
upper,upper_teeth=build_teeth("upper",uc,.023*ratio,.019*ratio,mp0[2]+.001,True,dims,enamel)
lower,lower_teeth=build_teeth("lower",uc,.022*ratio,.018*ratio,mp0[2]-.002,False,dims,enamel)
tongue=ellipsoid("tongue",mp0+np.array([0,.018,-.009]),(mw*.32,.017,.004),tonguemat)
tongue.parent=lower
# Separate hair locks: derive length and color from actual isolated hair silhouette.
# Individual ribbons with tapered ends, not a closed helmet mesh.
hair_names=["front","front45","side90","back","side270","front315"]
hair_images=[np.asarray(Image.open(root/"source/03_groom"/(s+".webp")).convert("RGB")) for s in hair_names]
hm=[];hb=[]
for imh in hair_images:
    a=imh.astype(float);m=(a[:,:,0]-a[:,:,2]>12)&(a[:,:,0]-a[:,:,1]>3)
    m[:4]=False;m[-4:]=False;m[:,:4]=False;m[:,-4:]=False
    ys,xs=np.where(m)
    if len(xs)<500:raise RuntimeError("invalid isolated hair image")
    hm.append(m);hb.append((float(xs.min()),float(xs.max()),float(ys.min()),float(ys.max())))
# Use the observed head breadth and isolated hair aspect; unknown camera scale is explicit.
zmax=float(V[:,2].max());headwidth=float(np.percentile(V[:,0],99)-np.percentile(V[:,0],1))
rx=headwidth*.53;ry=max(.055,float(np.percentile(V[:,1],99)-np.percentile(V[:,1],1))*.50)
hairheight=np.median([(b[3]-b[2])/(b[1]-b[0]) for b in hb])*headwidth*1.28
rng=np.random.default_rng(271)
hv=[];hf=[];hc=[];flex=[]
for j in range(360):
    t=2*math.pi*(j%120)/120 + rng.normal(0,.035)
    layer=j//120
    # Determine which source view observes the lock most directly.
    a=np.array([math.sin(math.radians(v))*math.cos(t)-math.cos(math.radians(v))*math.sin(t) for v in [0,45,90,180,270,315]])
    i=int(np.argmax(a));box=hb[i];imh=hair_images[i];m=hm[i]
    yaw=math.radians([0,45,90,180,270,315][i]);u=(math.cos(t)*math.cos(yaw)+math.sin(t)*math.sin(yaw))
    colx=int(np.clip((box[0]+box[1])*.5+u*(box[1]-box[0])*.43,4,507))
    ys=np.where(m[:,max(0,colx-4):min(512,colx+5)].any(1))[0]
    if not len(ys):continue
    frac=np.clip((ys[-1]-box[2])/max(1,box[3]-box[2]),.23,1)
    # Front central bangs are short; observed source columns control the length.
    length=hairheight*frac*(.90+.05*layer)*rng.uniform(.91,1.04)
    ztip=zmax+.012-length
    rootangle=t-.27-.07*layer
    rootpos=np.array([rx*.18*math.cos(rootangle),ry*.18*math.sin(rootangle),zmax+.004+.002*layer])
    mid=np.array([rx*(1.05+.06*layer)*math.cos(t-.17),ry*(1.05+.06*layer)*math.sin(t-.17),zmax-length*.42])
    tip=np.array([rx*(.97+.04*layer)*math.cos(t+.10),ry*(.97+.04*layer)*math.sin(t+.10),ztip])
    width=.0037*rng.uniform(.7,1.3);N=19;start=len(hv)
    ys0=ys
    for k in range(N):
        u0=k/(N-1)
        q=(1-u0)**2*rootpos+2*u0*(1-u0)*mid+u0*u0*tip
        tangent=np.array([-math.sin(t),math.cos(t),0.])
        normal=np.array([math.cos(t),math.sin(t),0.])
        taper=max(.035,math.sin(math.pi*(.12+.88*u0))**.65)
        yy=int(ys0[min(len(ys0)-1,int(u0*(len(ys0)-1)))])
        cols=np.flatnonzero(m[yy])
        xx=colx if m[yy,colx] else int(cols[np.argmin(abs(cols-colx))]) if len(cols) else colx
        rgb=rgblinear(imh[yy,xx])
        for h in (-1,0,1):
            pos=q+tangent*h*width*taper+normal*.00065*(1-h*h)
            hv.append(pos);hc.append([*np.clip(rgb*(.94+.06*(1-h*h)),0,1),1]);flex.append(u0*u0)
    for k in range(N-1):
        for h in range(2):
            v0=start+k*3+h;hf.append((v0,v0+1,v0+4,v0+3))
hair=make_mesh("Iris_independent_hair_locks",np.asarray(hv).tolist(),hf,hairmat);colmat(hair,hc)
hair.data.materials[0].use_backface_culling=False
hair.shape_key_add(name="Basis");key=hair.shape_key_add(name="hair_sway")
H=np.asarray(hv);F=np.asarray(flex)
key.data.foreach_set("co",(H+np.column_stack((.004*F,np.zeros(len(F),float),.001*F))).astype(np.float32).ravel())
# Ear shape is explicitly estimated: source ear measurements are not yet calibrated.
# Avoid adding a second ear on top of the retained silhouette in this review.
# Generate common named animations, simultaneous shape changes and lower dental movement.
animated=[head,*patches]
scene=bpy.context.scene;scene.render.fps=30
clips=[]
def clip_shape(name,obs):
    for ob in obs:
        if not ob.data.shape_keys or name not in ob.data.shape_keys.key_blocks:continue
        sk=ob.data.shape_keys;kb=sk.key_blocks[name];sk.animation_data_create()
        act=bpy.data.actions.new(name+"_"+ob.name);sk.animation_data.action=act
        for frame,value in [(1,0.),(8,1.),(16,0.)]:
            kb.value=value;kb.keyframe_insert("value",frame=frame)
        sk.animation_data.action=None
        tr=sk.animation_data.nla_tracks.new();tr.name=name;tr.strips.new(name,1,act)
        tr.mute=True;kb.value=0
for name in poses:
    clip_shape(name,animated);clips.append(name)
    if name in "AIUEO" or name in ["joy_strong","fun_strong","anger_strong","sad_strong"]:
        delta=poses[name];opening=max(0,float((delta[14,1]-delta[13,1])*scale))
        lower.animation_data_create();act=bpy.data.actions.new(name+"_lower_jaw");lower.animation_data.action=act
        for frame,val in [(1,0),(8,1),(16,0)]:
            lower.location=(0,opening*.12*val,-opening*.50*val);lower.keyframe_insert("location",frame=frame)
        lower.animation_data.action=None;tr=lower.animation_data.nla_tracks.new();tr.name=name;tr.strips.new(name,1,act);tr.mute=True;lower.location=(0,0,0)
clip_shape("hair_sway",[hair]);clips.append("hair_sway")
# Render still poses directly with morph values. Do not claim motion/physics pass.
scene.render.engine="BLENDER_WORKBENCH";scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format="JPEG";scene.render.image_settings.quality=94
sh=scene.display.shading;sh.color_type="VERTEX";sh.light="STUDIO";sh.show_shadows=False;sh.show_specular_highlight=False
cam=scene.camera;cam.data.ortho_scale=.37
target=Vector((0,0,zmax*.53))
def setpose(name):
    for ob in animated:
        for k in ob.data.shape_keys.key_blocks:
            if k.name!="Basis":k.value=float(k.name==name)
    opening=max(0,float((poses[name][14,1]-poses[name][13,1])*scale)) if name in poses else 0.
    lower.location=(0,opening*.12,-opening*.5)
def render(name,angle,withhair=True):
    setpose(name);hair.hide_render=not withhair
    t=math.radians(angle);cam.location=target+Vector((math.sin(t),-math.cos(t),0));cam.rotation_euler=(target-cam.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath=str((out/f"{name}_{angle:03}_{'hair' if withhair else 'bald'}.jpg").resolve());bpy.ops.render.render(write_still=True)
for a in [0,45,90,180,270,315]:render("neutral",a);render("neutral",a,False)
for name in ["joy","joy_mid","joy_strong","anger","anger_mid","anger_strong","sad","sad_mid","sad_strong","fun","fun_mid","fun_strong","A","I","U","E","O","blink","blink_L","blink_R"]:
    if name in poses:render(name,0)
setpose("neutral");hair.hide_render=False
# NLA exporter merges same track names across mesh shape keys where supported.
# Unmute only for export; evaluate neutral at the first frame.
for ob in [*animated,hair,lower]:
    ad=ob.animation_data if ob==lower else ob.data.shape_keys.animation_data
    if ad:
        for tr in ad.nla_tracks:tr.mute=False
scene.frame_set(1)
bpy.ops.object.select_all(action="DESELECT")
for ob in bpy.data.objects:
    if ob.type in {"MESH","EMPTY"}:ob.select_set(True)
bpy.context.view_layer.objects.active=head
bpy.ops.wm.save_as_mainfile(filepath=str((out/"iris_P274_INTEGRATED_REVIEW.blend").resolve()))
glb=out/"iris_P274_INTEGRATED_REVIEW.glb"
bpy.ops.export_scene.gltf(filepath=str(glb.resolve()),export_format="GLB",use_selection=True,export_animations=True)
import struct
data=glb.read_bytes();length=struct.unpack_from("<I",data,12)[0];g=json.loads(data[20:20+length])
report={"stage":"P274_INTEGRATED_EXPERIMENT_NOT_P245_APPROVED","blender_version":bpy.app.version_string,"used_source_images":{"01_bald":["front","P273 source-derived neutral geometry"],"03_groom":hair_names,"04_expression":["neutral"]+[k.split("/")[-1] for k in used if k.startswith("04_")],"05_viseme":["neutral"]+[k.split("/")[-1] for k in used if k.startswith("05_")]},"source_alignment_residual_px":errors,"neutral_alignment_rms_px":neutral_err,"skipped_source_detections":skipped,"apertures":ap_audit,"hair_locks_vertices":len(hv),"teeth_count":len(upper_teeth)+len(lower_teeth),"requested_clip_names":clips,"exported_animations":[a.get("name") for a in g.get("animations",[])],"meshes":len(g.get("meshes",[])),"releaseApproved":False,"limitations":["approximate facial depth and camera calibration; frontal projection not a validated PBR texture","eye and lip ring seam positions match cut boundary in neutral but collision and closed-eye visibility not yet validated","ear remains base silhouette, not separately reconstructed","groom is provisional source-informed ribbon locks, not verified 6-view shape or physical hair simulation","expression and mouth morph estimates, not calibrated P245 parity or full combinations/voice timing","requires actual render and animation review before release"]}
bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(glb.resolve()))
report["glb_reimported"]=any(o.type=="MESH" for o in bpy.data.objects)
assert report["glb_reimported"]
(out/"used_images_and_audit.json").write_text(json.dumps(report,indent=2))
print(json.dumps(report))
