"""P182 skin-only reference review.
P178 front/profile image ref_crop.png (1880x730) was visually inspected.
Coordinates below are manually selected image landmarks, not calibrated photogrammetry.
No previous GLB, no standalone cheek/jaw/nose spheres, no decimation.
Blender-native scripted surface shaping; not a human brush session.
"""
import bpy, math, sys, json
from mathutils import Vector
from pathlib import Path
from math import sin,cos,pi,sqrt,exp
out=Path(sys.argv[sys.argv.index('--')+1]).resolve();out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
def mat(name,col):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);return m
skin=mat('Skin clay',(.74,.48,.40));lidmat=mat('Lid rim',(.54,.28,.25))
lip=mat('Lip clay',(.59,.30,.29));seam=mat('Lip seam',(.22,.085,.07))
white=mat('Sclera',(.87,.83,.77));iris=mat('Iris',(.20,.29,.41));pupil=mat('Pupil',(.035,.04,.055));lash=mat('Lash',(.09,.055,.045));brow=mat('Brow',(.35,.24,.18))
def mesh(name,v,f,material,collection=None):
    d=bpy.data.meshes.new(name);d.from_pydata(v,[],f);d.update();o=bpy.data.objects.new(name,d)
    (collection or bpy.context.collection).objects.link(o);d.materials.append(material)
    for p in d.polygons:p.use_smooth=True
    return o
def xyz(u,v,p):return ((u-386)/520,(p-1500)/520,(543-v)/520)
def clamp(x,a=0,b=1):return min(b,max(a,x))
def g(u,v,x,y,sx,sy):return exp(-((u-x)/sx)**2-((v-y)/sy)**2)
# y, half-width, central anterior depth without nose/lips, lateral depth, posterior depth.
# visible jaw, chin, nose and mouth positions are constrained by P178; obscured skull is estimated.
rows=[
(32,2,1548,1550,1552),(45,76,1480,1552,1630),(75,122,1442,1550,1690),
(110,150,1414,1554,1730),(150,166,1404,1558,1760),(200,170,1407,1560,1775),
(250,166,1411,1560,1773),(280,163,1417,1560,1767),(315,159,1422,1560,1758),
(345,158,1418,1557,1740),(375,155,1413,1551,1720),(400,151,1413,1546,1700),
(425,143,1418,1538,1675),(450,132,1418,1529,1650),(475,113,1421,1518,1621),
(495,91,1423,1502,1590),(515,59,1421,1477,1550),(532,29,1430,1456,1494),
(543,1.2,1450,1451,1452)]
def interp(v,k):
    v=clamp(v,rows[0][0],rows[-1][0])
    j=next((j for j in range(len(rows)-1) if rows[j][0]<=v<=rows[j+1][0]),len(rows)-2)
    a,b=rows[j],rows[j+1];prev=rows[max(0,j-1)];nxt=rows[min(len(rows)-1,j+2)]
    d=b[0]-a[0];t=(v-a[0])/d
    slope=(b[k]-a[k])/d
    m0=(b[k]-prev[k])/(b[0]-prev[0]);m1=(nxt[k]-a[k])/(nxt[0]-a[0])
    # monotone interval; prevent artificial overshoot in the silhouette.
    if slope==0:m0=m1=0
    else:
        m0=clamp(m0/slope,0,3)*slope;m1=clamp(m1/slope,0,3)*slope
    return (2*t**3-3*t*t+1)*a[k]+(t**3-2*t*t+t)*d*m0+(-2*t**3+3*t*t)*b[k]+(t**3-t*t)*d*m1
# Sculpt layers: displacement in profile pixel coordinates, negative = anterior.
# Independent editable region masks are retained, but skin surface is continuous.
layers=[
('forehead',386,216,122,83,-4),
('glabella',386,294,24,42,-8),
('nose_bridge',386,350,19,58,-25),
('nose_tip',386,397,19,19,-34),
('nose_columella',386,416,10,13,-8),
('nasal_ala_L',406,408,15,12,-11),('nasal_ala_R',366,408,15,12,-11),
('nostril_L',403,418,7,5,5),('nostril_R',369,418,7,5,5),
('cheek_L',475,365,61,48,-13),('cheek_R',297,365,61,48,-13),
('orbit_L',470,315,52,28,10),('orbit_R',302,315,52,28,10),
('brow_ridge_L',470,279,50,18,-5),('brow_ridge_R',302,279,50,18,-5),
('lower_lid_L',470,343,50,12,-4),('lower_lid_R',302,343,50,12,-4),
('philtrum_L',393,437,5,14,-3),('philtrum_R',379,437,5,14,-3),
('muzzle',386,449,54,24,-7),
('upper_lip',386,456,37,7,-9),('lower_lip',386,475,34,10,-10),
('lip_chin_groove',386,489,43,7,4),('chin',386,514,42,17,-6)]
def disp(u,v):
    return sum(a*g(u,v,x,y,sx,sy) for _,x,y,sx,sy,a in layers)
def front(u,v):
    w=max(.1,interp(v,1));q=clamp((u-386)/w,-.999999,.999999)
    c=sqrt(max(0,1-q*q));a=interp(v,2);m=interp(v,3)
    return m-(m-a)*c**.48+disp(u,v)*c**.6
def opening(u,v):
    for s in (-1,1):
        q=(u-(386+s*84))*s/52
        if abs(q)>=1:continue
        mid=316-5*q
        shape=(1-q*q)**.72
        if mid-21*shape<v<mid+20*shape:return True
    return False
N=384;K=420;verts=[];faces=[];uv=[];regionfaces={n:[] for n,*_ in layers}
for i in range(K+1):
    v=32+(543-32)*i/K;w=interp(v,1);mid=interp(v,3);back=interp(v,4)
    for j in range(N):
        t=2*pi*j/N;u=386+w*sin(t);c=cos(t)
        p=front(u,v) if c>=0 else mid+(back-mid)*(-c)
        verts.append(xyz(u,v,p));uv.append((u,v,c))
for i in range(K):
    for j in range(N):
        a=i*N+j;b=i*N+(j+1)%N;q=(a,b,b+N,a+N)
        u=sum(uv[k][0] for k in q)/4;v=sum(uv[k][1] for k in q)/4;c=sum(uv[k][2] for k in q)/4
        if c>0 and opening(u,v):continue
        faces.append(tuple(reversed(q)))
        if c>.15:
            for n,x,y,sx,sy,_ in layers:
                if ((u-x)/sx)**2+((v-y)/sy)**2<2.25:regionfaces[n].append(tuple(reversed(q)))
faces.append(tuple(range(N)));faces.append(tuple(reversed(range(K*N,(K+1)*N))))
head=mesh('Head_continuous_sculpt',verts,faces,skin)
bpy.context.view_layer.objects.active=head;head.select_set(True)
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.mesh.normals_make_consistent(inside=False);bpy.ops.object.mode_set(mode='OBJECT')
# Source-region copies are non-rendered editable pieces, not additional visible skin.
src=bpy.data.collections.new('Editable anatomical regions');bpy.context.scene.collection.children.link(src)
for n,fs in regionfaces.items():
    ids=sorted(set(i for f in fs for i in f));remap={a:i for i,a in enumerate(ids)}
    if ids:mesh(n,[verts[i] for i in ids],[tuple(remap[i] for i in f) for f in fs],skin,src)
src.hide_render=True;src.hide_viewport=True
# Neck starts behind mandible; use a curved section, not a hanging sphere.
vv=[];ff=[];NN=128;R=65
for i in range(R+1):
    t=i/R;v=473+179*t;w=64+8*t+16*t**4;pf=1510+21*t;pb=1647+5*t
    for j in range(NN):
        a=2*pi*j/NN;vv.append(xyz(386+w*sin(a),v,(pf+pb)/2-(pb-pf)/2*cos(a)))
for i in range(R):
    for j in range(NN):
        a=i*NN+j;b=i*NN+(j+1)%NN;ff.append((a,b,b+NN,a+NN))
ff.extend([tuple(reversed(range(NN))),tuple(range(R*NN,(R+1)*NN))])
neck=mesh('Neck',vv,ff,skin)
def ellipsoid(name,u,v,p,sx,sv,sp,m):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=96,ring_count=64,location=xyz(u,v,p))
    o=bpy.context.object;o.name=name;o.scale=(sx/520,sp/520,sv/520);o.data.materials.append(m)
    for f in o.data.polygons:f.use_smooth=True
    return o
# Eyelid opening matches the image, with a rim transitioning from skin to globe.
for s in (-1,1):
    u0=386+s*84;v0=315;p0=1470;rx=56;ry=45;rz=56;tag='L' if s==1 else 'R'
    ellipsoid('Eye_'+tag,u0,v0,p0,rx,ry,rz,white)
    def globe(u,v):
        return p0-rz*sqrt(max(.015,1-((u-u0)/rx)**2-((v-v0)/ry)**2))
    def cap(name,r,material,offset):
        vv=[xyz(u0,v0,globe(u0,v0)-offset)];ff=[];S=96;R=24
        for i in range(1,R+1):
            for j in range(S):
                a=2*pi*j/S;u=u0+r*i/R*cos(a);v=v0+r*i/R*sin(a);vv.append(xyz(u,v,globe(u,v)-offset))
        for j in range(S):ff.append((0,1+j,1+(j+1)%S))
        for i in range(R-1):
            for j in range(S):
                a=1+i*S+j;b=1+i*S+(j+1)%S;ff.append((a,b,b+S,a+S))
        return mesh(name,vv,ff,material)
    cap('Iris_'+tag,24,iris,.6);cap('Pupil_'+tag,11,pupil,1.1)
    for up in (True,False):
        vv=[];ff=[];S=160;R=16
        for i in range(S+1):
            q=-1+2*i/S;sh=max(0,1-q*q)**.72;mid=316-5*q
            u=u0+s*52*q;v=mid+(-21 if up else 20)*sh
            for j in range(R+1):
                t=j/R;uo=u+s*q*4*t;vo=v+(-1 if up else 1)*(5+7*sh)*t
                pi0=globe(u,v)-1;po=front(uo,vo)-.3
                p=pi0*(1-t)+po*t-2*sin(pi*t)*sh
                vv.append(xyz(uo,vo,p))
        for i in range(S):
            for j in range(R):
                a=i*(R+1)+j;ff.append((a,a+1,a+R+2,a+R+1))
        mesh(('Upper' if up else 'Lower')+'_lid_'+tag,vv,ff,skin)
        if up:
            vv=[];ff=[]
            for i in range(S+1):
                q=-1+2*i/S;sh=max(0,1-q*q)**.72;u=u0+s*52*q;v=316-5*q-21*sh
                for j in range(2):vv.append(xyz(u,v-j*(1+3*sh),globe(u,v)-1.9-j*.2))
            for i in range(S):ff.append((2*i,2*i+1,2*i+3,2*i+2))
            mesh('Lash_'+tag,vv,ff,lash)
    vv=[];ff=[]
    for i in range(81):
        q=-1+2*i/80;u=u0+s*45*q;v=272-8*(1-q*q)-3*q
        for j in range(2):
            z=v+(j-.5)*(1+4*(1-q*q));vv.append(xyz(u,z,front(u,z)-.9))
    for i in range(80):ff.append((2*i,2*i+1,2*i+3,2*i+2))
    mesh('Brow_'+tag,vv,ff,brow)
# Lip surfaces follow the same head field; no tube or floating lip spheres.
for upper in (True,False):
    vv=[];ff=[];S=160;R=20
    for i in range(S+1):
        q=-1+2*i/S;u=386+46*q;sh=max(0,1-q*q)**.8
        mid=464-2*(1-q*q);edge=mid+(-1 if upper else 1)*(9 if upper else 13)*sh
        if upper:edge-=2*exp(-((abs(q)-.3)/.18)**2)*sh
        for j in range(R+1):
            t=j/R;v=mid+(edge-mid)*t;vv.append(xyz(u,v,front(u,v)-.55-.65*sin(pi*t)*sh))
    for i in range(S):
        for j in range(R):
            a=i*(R+1)+j;ff.append((a,a+1,a+R+2,a+R+1))
    mesh(('Upper' if upper else 'Lower')+'_lip',vv,ff,lip)
vv=[];ff=[]
for i in range(161):
    q=-1+2*i/160;u=386+46*q
    for j in range(2):
        v=464-2*(1-q*q)+(j-.5)*1.3*max(0,1-q*q)**.5;vv.append(xyz(u,v,front(u,v)-1.4))
for i in range(160):ff.append((2*i,2*i+1,2*i+3,2*i+2))
mesh('Lip_seam',vv,ff,seam)
# Ear pinna: sculpted relief patch with helix, concha and antihelix.
for s in (-1,1):
    vv=[];ff=[];N2=128;K2=44
    for i in range(K2+1):
        r=max(.001,i/K2)
        for j in range(N2):
            a=2*pi*j/N2;v=352+60*r*sin(a);p=1650+30*r*cos(a)-8*r*sin(a)
            h=8+15*exp(-((r-.84)/.15)**2)+7*exp(-((r-.48)/.12)**2)-6*exp(-(r/.34)**2)
            u=386+s*(145+h-13*r*sin(a)**2)
            vv.append(xyz(u,v,p))
    for i in range(K2):
        for j in range(N2):
            a=i*N2+j;b=i*N2+(j+1)%N2;ff.append((a,b,b+N2,a+N2) if s>0 else (b,a,a+N2,b+N2))
    o=mesh('Ear_'+('L' if s>0 else 'R'),vv,ff,skin);m=o.modifiers.new('Pinna thickness','SOLIDIFY');m.thickness=.012
# Review only: no GLB. Render real Blender geometry at fixed orthographic views.
scene=bpy.context.scene;scene.render.engine='BLENDER_WORKBENCH'
scene.display.shading.light='STUDIO';scene.display.shading.color_type='MATERIAL';scene.display.shading.show_cavity=True
scene.display.shading.cavity_type='BOTH';scene.display.shading.background_type='WORLD'
if scene.world is None:scene.world=bpy.data.worlds.new('Review world')
scene.world.color=(.10,.10,.10)
scene.render.resolution_x=720;scene.render.resolution_y=860;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='JPEG'
bpy.ops.object.camera_add();cam=bpy.context.object;cam.data.type='ORTHO';cam.data.ortho_scale=1.43;scene.camera=cam
target=Vector((0,.13,.36))
for a in (0,45,90,180):
    t=math.radians(a);cam.location=target+Vector((3*sin(t),-3*cos(t),0));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    scene.render.filepath=str(out/('skin_'+str(a)+'.jpg'));bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out/'P182_skin.blend'))
(out/'review.json').write_text(json.dumps(dict(releaseApproved=False,vertices=len(verts),faces=len(faces),method='manual image landmarks, continuous scripted relief; hidden skull inferred',source_regions=list(regionfaces),glb=False,hair=False),ensure_ascii=False,indent=2))
