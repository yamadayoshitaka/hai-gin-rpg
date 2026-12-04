"""P181: image-traced independent clay parts, Blender-native review candidate.
Source: P178 design sheet, ref_crop.png 1880x730. Front and profile coordinates
are provisional image-guided estimates; hair-hidden geometry is estimated.
No P178/P179/P180 GLB input, no decimation, no approval claim.
"""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
from math import sin,cos,pi
out=Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def material(n,c,r=.55):
    m=bpy.data.materials.new(n);m.diffuse_color=(*c,1);m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*c,1);p.inputs['Roughness'].default_value=r
    return m
skin=material('skin',(.76,.48,.38));lip=material('lip',(.54,.22,.22));mouth=material('mouth interior',(.07,.02,.025))
white=material('sclera',(.87,.83,.79));iris=material('iris',(.19,.24,.35));black=material('pupil',(.025,.019,.027));lash=material('lash',(.08,.045,.035))
hairm=[material('hair tone '+str(i),(.55+.062*i,.40+.054*i,.26+.05*i)) for i in range(5)]
blue=material('ribbon',(.025,.045,.17));gold=material('gold',(.65,.37,.095),.3)
def active(o):
    bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.context.view_layer.objects.active=o
def mesh(n,vs,fs,m):
    d=bpy.data.meshes.new(n);d.from_pydata(vs,[],fs);d.update();o=bpy.data.objects.new(n,d);bpy.context.collection.objects.link(o);d.materials.append(m)
    active(o);bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
    for p in d.polygons:p.use_smooth=True
    return o
def ball(n,loc,scale,m,seg=96):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg,ring_count=seg//2,location=loc);o=bpy.context.object;o.name=n;o.scale=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True);o.data.materials.append(m)
    for p in o.data.polygons:p.use_smooth=True
    return o
def remesh(o,size):
    active(o);o.data.remesh_voxel_size=size;bpy.ops.object.voxel_remesh()
    for p in o.data.polygons:p.use_smooth=True
def relax(o,n=5,f=.3):
    active(o);m=o.modifiers.new('Clay surface relax','SMOOTH');m.factor=f;m.iterations=n;bpy.ops.object.modifier_apply(modifier=m.name)
def boolean(o,c):
    active(o);m=o.modifiers.new('Sculpt carve','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=c;bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(c,do_unlink=True)
# source rows: front pixel y, left/right face silhouette, profile anterior pixel
# profile y mapping matches eye/chin; posterior rows are hidden-surface estimates
rows=[(45,380,392,1550,1558),(90,285,487,1445,1700),(145,245,525,1409,1745),(195,227,545,1395,1767),(245,225,547,1398,1770),(280,226,546,1405,1765),(315,229,543,1410,1754),(350,230,542,1400,1735),(375,232,540,1380,1718),(400,237,535,1367,1695),(420,242,530,1388,1676),(440,249,523,1402,1659),(460,264,508,1400,1640),(480,279,493,1418,1615),(500,308,464,1423,1570),(520,340,432,1430,1510),(543,385,387,1451,1455)]
# separate neutral base profile: nose and lips are sculpted independently below
base=[1550,1445,1409,1395,1398,1405,1418,1419,1420,1419,1417,1416,1418,1424,1429,1434,1451]
def xyz(u,v,p):
    return ((u-386)/520,(p-1500)/520,(543-v)/520)
def interp(a,b,t):return a+(b-a)*t
vs=[];fs=[];N=256;K=288
for i in range(K+1):
    v=543-(543-45)*i/K
    j=next((j for j in range(len(rows)-1) if rows[j][0]<=v<=rows[j+1][0]),len(rows)-2)
    a,b=rows[j],rows[j+1];t=(v-a[0])/(b[0]-a[0]);l,r,front,back=[interp(a[k],b[k],t) for k in range(1,5)]
    front=interp(base[j],base[j+1],t)
    for h in range(N):
        q=2*pi*h/N;c=cos(q);u=(l+r)/2+(r-l)/2*sin(q)
        p=(front+back)/2-(back-front)/2*(abs(c)**(.72 if c>0 else 1))*(1 if c>=0 else -1)
        vs.append(xyz(u,v,p))
for i in range(K):
    for j in range(N):
        a=i*N+j;b=i*N+(j+1)%N;fs.append((a,b,b+N,a+N))
fs.append(tuple(reversed(range(N))));fs.append(tuple(K*N+j for j in range(N)))
head=mesh('01 skull and face clay',vs,fs,skin)
# Individual image-anchored clay masses. Preserve originals in hidden collection.
clays=[head]
def clay(n,u,v,p,s,m=skin):
    o=ball(n,xyz(u,v,p),tuple(x/520 for x in s),m);clays.append(o);return o
clay('02 neck clay',386,569,1556,(74,79,115))
for s in (-1,1):
    clay('03 cheek '+str(s),386+s*86,379,1427,(59,38,62))
    clay('04 jaw transition '+str(s),386+s*56,475,1450,(54,53,53))
clay('05 nasal bridge',386,362,1403,(20,35,67))
clay('06 nasal tip',386,402,1386,(24,21,18))
for s in (-1,1):clay('07 nasal ala '+str(s),386+s*19,409,1400,(13,15,13))
clay('08 muzzle',386,450,1423,(56,20,35))
clay('09 chin',386,512,1450,(43,27,27))
source=bpy.data.collections.new('Independent sculpt source parts');bpy.context.scene.collection.children.link(source)
for o in clays:
    c=o.copy();c.data=o.data.copy();source.objects.link(c);c.hide_render=True;c.hide_set(True)
active(head)
for o in clays:o.select_set(True)
bpy.ops.object.join();head.name='Head_skin_fused_clay';remesh(head,.0025);relax(head,9,.35)
# Local Inflate/Deflate equivalent: displace along each vertex normal with a smooth mask.
# Scripted sculpt geometry, not a manual UI brush stroke.
def inflate_region(o, center, radii, amount):
    o.data.update()
    c=Vector(center)
    changes=[]
    for v in o.data.vertices:
        p=v.co-c
        d=sum((p[i]/radii[i])**2 for i in range(3))
        if d<1:changes.append((v.index,v.normal.copy()*amount*(1-d)**3))
    for i,d in changes:o.data.vertices[i].co+=d
    o.data.update()
for s in (-1,1):
    inflate_region(head,xyz(386+s*86,379,1405),(.14,.09,.10),.010)
    inflate_region(head,xyz(386+s*83,346,1414),(.093,.075,.035),.005)
    inflate_region(head,xyz(386+s*19,409,1388),(.04,.045,.037),.004)
    inflate_region(head,xyz(386+s*83,321,1416),(.09,.08,.042),-.008)
inflate_region(head,xyz(386,402,1367),(.05,.05,.05),.006)
inflate_region(head,xyz(386,512,1430),(.09,.07,.045),.005)
inflate_region(head,xyz(386,195,1395),(.17,.09,.13),.004)
relax(head,3,.15)
# actual orbit/nostril carvings; separate eyeballs and lids shaped from front outlines.
def tube(n,pts,rs,m,sides=16):
    v=[];f=[]
    for i,p in enumerate(pts):
        p=Vector(p);t=Vector(pts[min(i+1,len(pts)-1)])-Vector(pts[max(i-1,0)]);t.normalize()
        a=t.cross(Vector((0,1,0)))
        if a.length<.001:a=t.cross(Vector((1,0,0)))
        a.normalize();b=t.cross(a).normalized();r=rs[i] if isinstance(rs,list) else rs
        for j in range(sides):v.append(p+r*(a*cos(2*pi*j/sides)+b*sin(2*pi*j/sides)))
    for i in range(len(pts)-1):
        for j in range(sides):
            a=i*sides+j;b=i*sides+(j+1)%sides;f.append((a,b,b+sides,a+sides))
    f.append(tuple(reversed(range(sides))));f.append(tuple((len(pts)-1)*sides+j for j in range(sides)))
    return mesh(n,v,f,m)
for s in (-1,1):
    u=386+s*83;tag='L' if s>0 else 'R'
    boolean(head,ball('orbit cutter',xyz(u,321,1438),(.099,.16,.044),skin))
    ball('Eye_'+tag,xyz(u,321,1458),(.097,.104,.097),white)
    ball('Iris_'+tag,xyz(u,321,1405),(.044,.008,.044),iris)
    ball('Pupil_'+tag,xyz(u,321,1400),(.019,.004,.019),black)
    for upper in (True,False):
        pts=[]
        for i in range(81):
            t=i/80;px=u+s*(-47+94*t);py=323+(-24 if upper else 19)*sin(pi*t)-3*t
            p=1425-17*sin(pi*t)+11*t*t
            pts.append(xyz(px,py,p))
        tube(('Upper' if upper else 'Lower')+'_lid_'+tag,pts,[.002+.004*sin(pi*i/80) for i in range(81)],skin)
        if upper:tube('Lash_'+tag,[(x,y-.004,z-.002) for x,y,z in pts],[.001+.002*sin(pi*i/80) for i in range(81)],lash)
    pts=[xyz(386+s*(44+91*i/64),273-12*sin(pi*i/64),1414+24*(i/64)**2) for i in range(65)]
    tube('Brow_'+tag,pts,[.001+.005*sin(pi*i/64) for i in range(65)],hairm[0])
    boolean(head,ball('nostril cutter',xyz(386+s*16,416,1392),(.016,.023,.009),skin))
    ball('Ear_'+tag,xyz(386+s*152,351,1653),(.045,.061,.107),skin)
    tube('Ear_helix_'+tag,[xyz(386+s*(166+7*sin(t)),351+51*sin(t),1653+26*cos(t)) for t in [2*pi*i/96 for i in range(97)]],.009,skin)
for upper in (True,False):
    pts=[];rs=[]
    for i in range(81):
        t=-1+2*i/80;v=465+(-8 if upper else 10)*(1-t*t)
        pts.append(xyz(386+45*t,v,1406+10*t*t));rs.append(.002+(.008 if upper else .011)*(1-t*t))
    tube(('Upper' if upper else 'Lower')+'_lip',pts,rs,lip,24)
tube('Mouth_seam',[xyz(386+45*t,465-2*t*t,1401+14*t*t) for t in [-1+2*i/80 for i in range(81)]],.0018,mouth)
# Individual sculpted hair ribbons. Main visible front guides traced from image;
# posterior layering inferred. Broad convex surfaces, tapered irregular ends.
def spline(pts,t):
    q=t*(len(pts)-1);i=min(len(pts)-2,int(q));u=q-i
    a,b,c,d=[Vector(pts[k]) for k in (max(0,i-1),i,i+1,min(len(pts)-1,i+2))]
    return .5*((2*b)+(-a+c)*u+(2*a-5*b+4*c-d)*u*u+(-a+3*b-3*c+d)*u*u*u)
def lock(n,guide,w,m):
    v=[];f=[];L=100;W=18
    for i in range(L+1):
        t=i/L;p=spline(guide,t);tan=(spline(guide,min(1,t+.001))-spline(guide,max(0,t-.001))).normalized()
        normal=Vector((p.x,p.y-.13,0.18 if t<.2 else 0)).normalized();side=tan.cross(normal).normalized()
        if side.length<.01:side=Vector((1,0,0))
        width=w*(.38+.62*sin(pi*min(.99,t+.12))**.5)*max(.015,(1-t)**.45)
        for j in range(W+1):
            u=2*j/W-1;v.append(p+side*width*u+normal*.014*(1-u*u)*sin(pi*min(.99,t+.06)))
    for i in range(L):
        for j in range(W):
            a=i*(W+1)+j;f.append((a,a+1,a+W+2,a+W+1))
    o=mesh(n,v,f,m);active(o);mod=o.modifiers.new('Ribbon thickness','SOLIDIFY');mod.thickness=.002;bpy.ops.object.modifier_apply(modifier=mod.name);return o
hair=[]
# cap over scalp, side/rear only
v=[];f=[];N=192;K=80
for i in range(K+1):
    t=max(.001,i/K)
    for j in range(N):
        a=2*pi*j/N;u=t*(1.18+.82*(1-cos(a))/2)
        v.append((.337*sin(u)*sin(a),.15-.39*sin(u)*cos(a),.55+.49*cos(u)))
for i in range(K):
    for j in range(N):
        a=i*N+j;b=i*N+(j+1)%N;f.append((a,b,b+N,a+N))
hair.append(mesh('Hair_scalp',v,f,hairm[2]))
for layer in range(3):
    for j in range(24):
        a=.78+(2*pi-1.56)*j/23;r=.34+.018*layer;end=-.29-.08*sin(j*1.9+layer)-.05*layer
        guide=[(.08*sin(a),.15-.08*cos(a),1.025),(r*sin(a),.15-(r+.035)*cos(a),.77),(r*sin(a),.15-(r+.05)*cos(a),.38),((r+.035)*sin(a+.14*sin(j)),.15-(r+.07)*cos(a),.02),((r+.07)*sin(a+.20*sin(j+layer)),.15-(r+.09)*cos(a),end)]
        hair.append(lock('Hair_rear_%d_%02d'%(layer,j),guide,.055-layer*.008,hairm[(j+layer)%5]))
# front projected curves in pixel coordinates
guides=[
 [(379,62,1442),(315,123,1385),(264,215,1376),(231,329,1388),(181,484,1410),(124,667,1450)],
 [(389,67,1440),(337,126,1374),(316,219,1362),(329,303,1385),(345,337,1402)],
 [(386,55,1438),(383,133,1360),(384,217,1352),(368,298,1376),(349,339,1402)],
 [(399,65,1440),(441,129,1376),(470,211,1364),(513,326,1385),(550,466,1405),(602,668,1440)],
 [(410,67,1442),(473,123,1385),(516,222,1376),(545,347,1395),(583,505,1430),(642,672,1480)],
 [(360,60,1440),(283,144,1380),(212,281,1396),(190,428,1422),(214,579,1435),(291,706,1450)],
 [(417,65,1440),(485,148,1380),(550,275,1396),(570,440,1422),(550,581,1435),(490,705,1450)]]
for j,g in enumerate(guides):
    hair.append(lock('Hair_front_%02d'%j,[xyz(*p) for p in g],.047 if j in (1,2) else .059,hairm[(j+2)%5]))
for s in (-1,1):
    for j in range(3):
        pts=[]
        for i in range(100):
            t=i/99;a=s*(.83+2.25*t);r=.357+.013*cos(2*pi*8*t+2*pi*j/3)
            pts.append((r*sin(a),.15-(r+.06)*cos(a),.86-.20*t+.015*sin(2*pi*8*t+2*pi*j/3)))
        hair.append(tube('Hair_braid_%s_%s'%(s,j),pts,.019,hairm[3],20))
    hair.append(lock('Hair_ribbon_'+str(s),[(s*.29,.35,.68),(s*.40,.43,.38),(s*.48,.49,.10),(s*.52,.53,-.20)],.06,blue))
# Save editable blend with hidden, individually sculpted source parts. Export visible meshes only.
source.hide_render=True;source.hide_viewport=True
scene=bpy.context.scene
bpy.ops.wm.save_as_mainfile(filepath=str(out/'P181_heroine_sculpt.blend'))
def export(name,with_hair):
    bpy.ops.object.select_all(action='DESELECT')
    for o in scene.objects:
        if o.type=='MESH' and source not in list(o.users_collection) and (with_hair or not o.name.startswith('Hair_')):o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(out/name),export_format='GLB',use_selection=True)
export('P181_skin.glb',False);export('P181_heroine.glb',True)
# Render actual mesh, front/three-quarter/profile/rear and skin-only.
scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_cavity=True
scene.display.shading.background_type='WORLD'
if scene.world is None:scene.world=bpy.data.worlds.new('Review world')
scene.world.color=(.075,.075,.075)
scene.render.resolution_x=640;scene.render.resolution_y=800;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='JPEG'
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=1.58;scene.camera=cam
target=Vector((0,.13,.36))
for state in ('full','skin'):
    for o in hair:o.hide_render=state=='skin'
    for i,a in enumerate((0,45,90,180,270)):
        t=math.radians(a);cam.location=target+Vector((3*sin(t),-3*cos(t),0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        scene.render.filepath=str(out/(state+'_'+str(a)+'.jpg'));bpy.ops.render.render(write_still=True)
# Explicit GLB reimport check.
for name in ('P181_skin.glb','P181_heroine.glb'):
    bpy.ops.wm.read_factory_settings(use_empty=True);bpy.ops.import_scene.gltf(filepath=str(out/name))
    counts=[len(o.data.polygons) for o in bpy.context.scene.objects if o.type=='MESH']
    assert counts and sum(counts)>10000
    (out/(name+'.json')).write_text(json.dumps(dict(meshes=len(counts),faces=sum(counts),releaseApproved=False,source='P178 image-guided estimated landmarks and depth',manual_sculpt=False,decimation=False),indent=2))
