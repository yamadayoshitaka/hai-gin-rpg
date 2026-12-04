"""P279: Blender-only REVIEW construction from Iris's recovered reference.
Not a P243 material gate pass; no production deployment.
Run using Blender --background --python-use-system-env --python this_file.
"""
import bpy, bmesh, math, json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from mathutils import Vector
R=Path('work/p279'); O=R/'out'; O.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,'tools/face-reconstruction')
from p232_anatomy import build_teeth, material, mesh, sphere
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
z=np.load(R/'source/iris_input.npz'); g=np.load(R/'source/iris_P224_grid.npz')['grid'].copy()
H,W=g.shape[:2]; S=680.; CY=230.4; imgs=z['img']; masks=z['mask']>0; angles=z['theta']
# The calibrated original grid is in pixels, x horizontal, y image-down, z front.
# All geometry objects, smoothing, modifiers, shape keys and export use Blender.
def world(p): return (float(p[0]/S),float(-p[2]/S),float((CY-p[1])/S))
def make_grid(name,grid):
    h,w=grid.shape[:2]; vs=[world(p) for p in grid.reshape(-1,3)]
    fs=[(i*w+j,i*w+(j+1)%w,(i+1)*w+(j+1)%w,(i+1)*w+j) for i in range(h-1) for j in range(w)]
    fs.extend([tuple(range(w-1,-1,-1)),tuple((h-1)*w+j for j in range(w))])
    me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob)
    for f in me.polygons:f.use_smooth=True
    return ob
head=make_grid('iris_skin',g)
# Protect midface features and silhouette, smooth rear and lateral ridges with a Blender modifier.
vg=head.vertex_groups.new(name='localized_ridge_repair')
for i,p in enumerate(g.reshape(-1,3)):
    x,y,d=p
    front=max(0,min(1,(d-12)/42))
    protect=front*(math.exp(-((y-130)/11)**2)+math.exp(-((y-154)/12)**2)*math.exp(-(x/17)**2)+math.exp(-((y-177)/8)**2)*math.exp(-(x/25)**2))
    neck=1 if y>195 else .70
    vg.add([i],max(.02,min(1,neck*(1-.88*min(1,protect)))), 'REPLACE')
sm=head.modifiers.new('Blender local ridge smoothing','SMOOTH');sm.factor=.66;sm.iterations=22;sm.vertex_group=vg.name
bpy.context.view_layer.objects.active=head;head.select_set(True);bpy.ops.object.modifier_apply(modifier=sm.name)
p=np.array([v.co[:] for v in head.data.vertices]).reshape(H,W,3);g=np.stack([p[:,:,0]*S,CY-p[:,:,2]*S,-p[:,:,1]*S],axis=-1)
# Cylindrical UV atlas: use actual six calibrated image projections, weighted by surface normals.
# Original RGB includes lighting; no claim of physically separated albedo.
def texmat(name,path,rough=.55):
    m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=rough
    t=m.node_tree.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(path.resolve()),check_existing=True);t.image.pack()
    m.node_tree.links.new(t.outputs['Color'],bs.inputs['Base Color']);return m
norm=np.array([v.normal[:] for v in head.data.vertices]).reshape(H,W,3)
norm=np.stack([norm[:,:,0],-norm[:,:,2],-norm[:,:,1]],axis=-1)
# Make normals point outward in projected frame.
rad=g-g.mean(axis=1,keepdims=True)
if np.mean((norm*rad).sum(-1))<0:norm=-norm
colors=np.zeros((H,W,3));weights=np.zeros((H,W))
for im,mask,t in zip(imgs,masks,angles):
    c,s=math.cos(t),math.sin(t)
    u=np.rint(160+g[:,:,0]*c+g[:,:,2]*s).astype(int).clip(0,319);v=np.rint(g[:,:,1]).astype(int).clip(0,319)
    facing=np.clip(-norm[:,:,0]*s+norm[:,:,2]*c,0,1)
    w=(facing+.001)**7*mask[v,u]
    if abs(t)<.001:w*=2.5
    colors+=im[v,u]*w[:,:,None];weights+=w
fallback=np.median(imgs[0][masks[0]],axis=0)
rgb=np.where(weights[:,:,None]>1e-7,colors/np.maximum(weights[:,:,None],1e-7),fallback).clip(0,255).astype('uint8')
atlas=Image.fromarray(np.concatenate([rgb,rgb[:,:1]],axis=1)).resize((2048,2048),Image.Resampling.BICUBIC)
atlas.save(O/'iris_skin_basecolor.png')
skin=texmat('Iris projected UV skin',O/'iris_skin_basecolor.png');head.data.materials.append(skin)
uv=head.data.uv_layers.new(name='Iris cylindrical UV')
for poly in head.data.polygons:
    js=[head.data.loops[k].vertex_index%W for k in poly.loop_indices]
    seam=0 in js and W-1 in js
    for k in poly.loop_indices:
        i,j=divmod(head.data.loops[k].vertex_index,W)
        uv.data[k].uv=(1.0 if seam and j==0 else j/W,1-i/(H-1))
# Fix normals without changing UV/index correspondence.
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
# Anatomical locations estimated from original calibrated front reference.
def front_depth(x,y):
    row=g[int(np.clip(y-g[0,0,1],0,H-1))]
    ids=np.argsort(abs(row[:,0]-x))[:10];return float(row[ids,2].max())
# Regional shapes on original facial surface; review approximations, not exact anatomical fits.
def shape(name,fn):
    if not head.data.shape_keys:head.shape_key_add(name='Basis')
    k=head.shape_key_add(name=name)
    for i,a in enumerate(k.data):
        x,y,d=g.reshape(-1,3)[i];dx,dy,dd=fn(x,y,d)
        a.co=world((x+dx,y+dy,d+dd))
    return k
def ga(x,y,cx,cy,wx,wy):return math.exp(-((x-cx)/wx)**2-((y-cy)/wy)**2)
def motion(kind,strength=1):
    def f(x,y,d):
        front=max(0,min(1,(d-12)/35)); lips=ga(x,y,0,177,25,12)
        corner=ga(x,y,17,177,7,8)+ga(x,y,-17,177,7,8);cheek=ga(x,y,27,157,17,19)+ga(x,y,-27,157,17,19)
        brows=ga(x,y,24,119,18,7)+ga(x,y,-24,119,18,7)
        eye=ga(x,y,24,130,15,6)+ga(x,y,-24,130,15,6)
        jaw=ga(x,y,0,198,43,31)*max(0,min(1,(y-177)/17))
        dx=dy=dd=0
        if kind in ('joy','fun'): dx=x*.10*lips;dy=-4*corner-2.5*cheek-1.5*brows;dd=1.5*cheek
        if kind=='anger':dy=3*brows+2*corner;dd=1.4*brows
        if kind=='sad':dy=3*corner-2.5*brows;dd=-cheek
        if kind in 'AIUEO' and len(kind)==1:
            op={'A':9,'I':2.5,'U':3.5,'E':4.5,'O':7}[kind];wide={'A':.02,'I':.23,'U':-.22,'E':.18,'O':-.15}[kind]
            dx=x*wide*lips;dy=op*jaw+op*.40*lips*math.tanh((y-177)/2);dd=(3 if kind in 'UO' else .6)*lips-2*jaw
        if kind in ('blink','blink_L','blink_R'):
            if kind=='blink' or (kind=='blink_L' and x<0) or (kind=='blink_R' and x>0):dy=(130-y)*.86*eye
        if kind=='brow_up':dy=-4*brows
        if kind=='brow_down':dy=3*brows
        return tuple(strength*front*a for a in (dx,dy,dd))
    return f
keys=[]
for kind in ('joy','anger','sad','fun'):
    for suf,w in [('',.5),('_mid',.78),('_strong',1.0)]:
        keys.append(shape(kind+suf,motion(kind,w)))
for kind in ('A','I','U','E','O','blink','blink_L','blink_R','brow_up','brow_down'):
    keys.append(shape(kind,motion(kind)))
# Separate internal anatomy. Estimated placement behind neutral surface; mouth/eye aperture topology remains review-grade.
enamel=material('Enamel',(.78,.73,.62),.27);oral=material('Oral',(.095,.022,.024),.8);tongue=material('Tongue',(.42,.09,.12),.48)
mouth_d=front_depth(0,177)-12
up,ut=build_teeth('upper',(0,-mouth_d/S),.025,.018,(CY-178)/S,True,[(.0055,.005,.006),(.005,.005,.0055),(.005,.006,.0065),(.005,.006,.005),(.0055,.007,.005),(.006,.007,.005),(.006,.007,.005)],enamel)
lo,lt=build_teeth('lower',(0,-mouth_d/S),.022,.016,(CY-180)/S,False,[(.004,.004,.005),(.0045,.005,.005),(.005,.005,.006),(.005,.006,.005),(.005,.006,.005),(.006,.007,.005),(.006,.007,.005)],enamel)
cav=sphere('oral_cavity',world((0,181,mouth_d-7)),.019,oral);cav.scale=(1.1,.85,.75)
tg=sphere('tongue',world((0,184,mouth_d-7)),.014,tongue);tg.scale=(.85,1.3,.35);tg.parent=lo
# Separate eye globes; texture carries existing eye appearance. No false assertion of integrated eye holes.
white=material('Sclera',(.78,.77,.73),.28);iris=material('Iris',(.12,.27,.36),.26);pupil=material('Pupil',(.012,.017,.02),.27)
eyes=[]
for sign,label in ((-1,'L'),(1,'R')):
    x=sign*24;dep=front_depth(x,130)
    glob=sphere('eye_'+label,world((x,130,dep-8)),.014,white);eyes.append(glob)
    ip=sphere('iris_'+label,world((x,130,dep-1)),.006,iris);ip.scale=(1,.22,1)
    pp=sphere('pupil_'+label,world((x,130,dep-.15)),.0025,pupil);pp.scale=(1,.25,1)
    for ob in (ip,pp):mw=ob.matrix_world.copy();ob.parent=glob;ob.matrix_world=mw
# Independent hair: source-only silhouette visual hull of six groom views.
# Source tiles are low-res, align with the calibrated head approximately.
names=['front','front45','side90','back','side270','front315']
groom=[];hair_imgs=[]
def foreground(im):
    arr=np.array(im.convert('RGB'));bg=np.median(np.concatenate([arr[:5].reshape(-1,3),arr[-5:].reshape(-1,3),arr[:,:5].reshape(-1,3),arr[:,-5:].reshape(-1,3)]),axis=0)
    m=np.linalg.norm(arr.astype(float)-bg,axis=-1)>29
    # Keep largest connected body via Blender's source image; remove frame margins.
    m[:3]=False;m[-3:]=False;m[:,:3]=False;m[:,-3:]=False
    yy,xx=np.where(m)
    if len(xx)<100:raise RuntimeError('Hair source foreground insufficient')
    return arr,m,(xx.min(),yy.min(),xx.max(),yy.max())
for n in names:
    path=R/'actions'/'03_groom'/(n+'.webp')
    if not path.exists():raise RuntimeError('Missing independent groom '+str(path))
    groom.append(foreground(Image.open(path)))
    q=R/'actions'/'02_hair'/(n+'.webp')
    hair_imgs.append(foreground(Image.open(q)) if q.exists() else None)
# Align groom silhouette with hair-bearing image extent, approximating overall scale from bald reference.
frames=[]
for j,(arr,m,bb) in enumerate(groom):
    x0,y0,x1,y1=bb; ratio=(y1-y0+1)/(x1-x0+1)
    t=angles[j];c,s=math.cos(t),math.sin(t)
    px=g[:,:,0]*c+g[:,:,2]*s
    width=float(px.max()-px.min())*1.15
    # Hair length is inferred from independent source aspect and the hair-bearing head extent.
    height=width*ratio
    if hair_imgs[j] is not None:
        _,_,hb=hair_imgs[j]; hh=hb[3]-hb[1]+1;hw=hb[2]-hb[0]+1
        height=min(height,220*1.25);width=max(width, min(width*1.4,220*hw/hh))
    center=float((px.max()+px.min())/2)
    frames.append((arr,m,bb,center,width,35.,height))
# Intersect silhouettes in 2.5-pixel voxel volume.
step=2.5; xs=np.arange(-105,106,step);ys=np.arange(30,290,step);ds=np.arange(-105,111,step)
X,Y,D=np.meshgrid(xs,ys,ds,indexing='ij');occ=np.ones(X.shape,bool)
for t,(_,m,bb,center,width,top,height) in zip(angles,frames):
    x0,y0,x1,y1=bb
    u=(x0+(X*math.cos(t)+D*math.sin(t)-center+width/2)/width*(x1-x0)).round().astype(int)
    v=(y0+(Y-top)/height*(y1-y0)).round().astype(int)
    inside=(u>=0)&(u<m.shape[1])&(v>=0)&(v<m.shape[0])
    occ &= inside & m[v.clip(0,m.shape[0]-1),u.clip(0,m.shape[1]-1)]
# Remove face and scalp volume, leave rooted surface shell and hanging side/rear hair.
for iy,y in enumerate(ys):
    if y<g[0,0,1] or y>g[-1,0,1]:continue
    row=g[int(round(y-g[0,0,1]))];cx,cd=row[:,[0,2]].mean(0)
    ax=X[:,iy,:]-cx;ad=D[:,iy,:]-cd
    rr=np.hypot(ax,ad);a=np.arctan2(ax,ad);ra=np.arctan2(row[:,0]-cx,row[:,2]-cd);rad=np.hypot(row[:,0]-cx,row[:,2]-cd)
    order=np.argsort(ra); lim=np.interp(a,ra[order],rad[order],period=2*math.pi)
    occ[:,iy,:] &= rr>lim-.6
    if y>111 and y<207:occ[:,iy,:] &= ~((D[:,iy,:]>22)&(abs(X[:,iy,:])<38))
if occ.sum()<100:raise RuntimeError('Hair visual hull empty: check original groom alignment')
# Surface mesh in Blender; exposed voxel faces welded by shared lattice corners.
verts=[];faces=[];lookup={}
dirs=[((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)]),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)])]
for i,j,k in np.argwhere(occ):
    for (a,b,c),corners in dirs:
        q=(i+a,j+b,k+c)
        if all(0<=q[l]<occ.shape[l] for l in range(3)) and occ[q]:continue
        face=[]
        for dx,dy,dz in corners:
            v=(int(i+dx),int(j+dy),int(k+dz))
            if v not in lookup:
                lookup[v]=len(verts);verts.append(world((xs[0]+(v[0]-.5)*step,ys[0]+(v[1]-.5)*step,ds[0]+(v[2]-.5)*step)))
            face.append(lookup[v])
        faces.append(face)
# Hair image atlas: actual source pixels, not a flat material.
tile=512; ha=Image.new('RGB',(tile*3,tile*2))
for j,(arr,*_) in enumerate(frames):ha.paste(Image.fromarray(arr).resize((tile,tile)),(j%3*tile,j//3*tile))
ha.save(O/'iris_hair_basecolor.png');hairmat=texmat('Iris groom projected UV',O/'iris_hair_basecolor.png',.5)
hair=mesh('iris_independent_groom',verts,faces,hairmat)
bpy.ops.object.select_all(action='DESELECT');hair.select_set(True);bpy.context.view_layer.objects.active=hair
sm=hair.modifiers.new('Blender groom smoothing','SMOOTH');sm.factor=.8;sm.iterations=12;bpy.ops.object.modifier_apply(modifier=sm.name)
uv=hair.data.uv_layers.new(name='Groom multiview UV')
for poly in hair.data.polygons:
    n=poly.normal; j=int(np.argmax([max(0,-n.x*math.sin(t)-n.y*math.cos(t)) for t in angles]))
    arr,m,bb,center,width,top,height=frames[j];x0,y0,x1,y1=bb;t=angles[j]
    for li in poly.loop_indices:
        v=hair.data.vertices[hair.data.loops[li].vertex_index].co;x=v.x*S;y=CY-v.z*S;d=-v.y*S
        u=(x0+(x*math.cos(t)+d*math.sin(t)-center+width/2)/width*(x1-x0))/arr.shape[1]
        vv=(y0+(y-top)/height*(y1-y0))/arr.shape[0]
        uv.data[li].uv=((j%3+min(.999,max(.001,u)))/3,1-(j//3+min(.999,max(.001,vv)))/2)
# Hair sway shape key, root fixed.
hair.shape_key_add(name='Basis');sw=hair.shape_key_add(name='hair_sway')
for v,k in zip(hair.data.vertices,sw.data):
    w=max(0,min(1,(.17-v.co.z)/.19))**2;k.co.x+=.018*w;k.co.y+=.006*w
# Keyframe actual morph clips in NLA for GLB exporter.
def clip(ob,key,name,amplitude=1):
    data=ob.data.shape_keys
    for k in data.key_blocks:k.value=0
    k=data.key_blocks[key]
    k.value=0;k.keyframe_insert('value',frame=1);k.value=amplitude;k.keyframe_insert('value',frame=15);k.value=0;k.keyframe_insert('value',frame=30)
    act=data.animation_data.action;act.name=name
    tr=data.animation_data.nla_tracks.new();tr.name=name;tr.strips.new(name,1,act);data.animation_data.action=None;tr.mute=True
for k in keys:clip(head,k.name,k.name)
clip(hair,'hair_sway','hair_sway')
# Eyes have real rotation clips; approximate independent internal eye motion.
for eye in eyes:
    for axis,sg,n in [(2,1,'look_left'),(2,-1,'look_right'),(0,1,'look_up'),(0,-1,'look_down')]:
        eye.rotation_euler=(0,0,0);eye.keyframe_insert('rotation_euler',frame=1);eye.rotation_euler[axis]=.17*sg;eye.keyframe_insert('rotation_euler',frame=15);eye.rotation_euler=(0,0,0);eye.keyframe_insert('rotation_euler',frame=30)
        a=eye.animation_data.action;a.name=n+'_'+eye.name;tr=eye.animation_data.nla_tracks.new();tr.name=n;tr.strips.new(n,1,a);eye.animation_data.action=None;tr.mute=True
# Lower dental jaw movement is included in viseme clips as matching NLA tracks.
for n,amount in [('A',.013),('I',.004),('U',.006),('E',.007),('O',.010)]:
    lo.location=(0,0,0);lo.keyframe_insert('location',frame=1);lo.location.z=-amount;lo.keyframe_insert('location',frame=15);lo.location.z=0;lo.keyframe_insert('location',frame=30)
    a=lo.animation_data.action;a.name=n+'_jaw';tr=lo.animation_data.nla_tracks.new();tr.name=n;tr.strips.new(n,1,a);lo.animation_data.action=None;tr.mute=True
# Save and export only model objects, not camera/lights.
bpy.ops.wm.save_as_mainfile(filepath=str((O/'iris_P279.blend').resolve()))
bpy.ops.object.select_all(action='SELECT')
bpy.ops.export_scene.gltf(filepath=str((O/'iris_P279_REVIEW.glb').resolve()),export_format='GLB',use_selection=True,export_animations=True,export_morph=True,export_nla_strips=True)
# Render actual Blender geometry, multiple views and selected expression poses.
scene=bpy.context.scene;scene.render.engine='BLENDER_EEVEE';scene.render.resolution_x=384;scene.render.resolution_y=384;scene.render.resolution_percentage=100
scene.world.color=(.22,.22,.22)
def aim(ob,target):ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler()
for name,loc,power,size in [('key',(.5,-.8,.8),40,.6),('fill',(-.5,-.4,.3),20,.5),('rim',(0,.5,.6),30,.5)]:
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;ob=bpy.data.objects.new(name,data);bpy.context.collection.objects.link(ob);ob.location=loc;aim(ob,(0,0,.11))
cam=bpy.data.cameras.new('review camera');ob=bpy.data.objects.new('review camera',cam);bpy.context.collection.objects.link(ob);scene.camera=ob;cam.type='ORTHO';cam.ortho_scale=.46
scene.render.image_settings.file_format='JPEG';tiles=[]
for name,ang,pose in [('front',0,None),('45',45,None),('side',90,None),('back',180,None),('315',315,None),('bald',0,None),('joy',0,'joy_strong'),('anger',0,'anger_strong'),('sad',0,'sad_strong'),('fun',0,'fun_strong'),('A',0,'A'),('O',45,'O'),('blink',0,'blink')]:
    for k in head.data.shape_keys.key_blocks:k.value=0
    if pose:head.data.shape_keys.key_blocks[pose].value=1
    hair.hide_render=name=='bald';t=math.radians(ang);ob.location=(-.75*math.sin(t),-.75*math.cos(t),.12);aim(ob,(0,0,.12))
    path=O/(name+'.jpg');scene.render.filepath=str(path.resolve());bpy.ops.render.render(write_still=True);tiles.append((name,path))
sheet=Image.new('RGB',(384*4,414*4),(35,38,43));draw=ImageDraw.Draw(sheet)
for i,(name,path) in enumerate(tiles):
    x=i%4*384;y=i//4*414;sheet.paste(Image.open(path),(x,y+30));draw.text((x+8,y+8),name,fill='white')
sheet.save(O/'iris_P279_review.jpg',quality=93)
# Actual GLB import checks.
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str((O/'iris_P279_REVIEW.glb').resolve()))
report={'blender':bpy.app.version_string,'mesh_count':sum(o.type=='MESH' for o in bpy.context.scene.objects),'actions':[a.name for a in bpy.data.actions],'skin_texture':True,'hair_texture':True,'hair_voxels':int(occ.sum()),'source_material_gate_pass':False,'releaseApproved':False,'limitations':['Approximate low-resolution six-view projection and groom alignment','Eyes and mouth lack verified continuous aperture topology; no collision proof','Morphs are estimated rather than reconstructed per expression image','Speech timing and viewer not validated','Hair sway is morph, not physics']}
(O/'audit.json').write_text(json.dumps(report,indent=2));print(json.dumps(report))
