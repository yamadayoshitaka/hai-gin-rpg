"""Head master: Blender 4.x, no external AI or runtime API. All materials procedural or sampled manually.
Run: blender -b -t 4 --python-exit-code 1 -P build.py -- assembly.json output
"""
import bpy,bmesh,sys,json,math,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:]; cfg=Path(args[0]);out=Path(args[1]).resolve();out.mkdir(parents=True,exist_ok=True)
d=json.loads(cfg.read_text());p=d['params']; groups={};audit={};meshes=[]; anchors={}; material={}; head_bvh=None; fit_stats={}; root_points={}; group_pivots={}; skin_map_path=cfg.parent/'reference'/'skin_observed.npy';skin_map=np.load(skin_map_path) if skin_map_path.exists() else None; raw_map_path=cfg.parent/'reference'/'front_observed.npy';raw_map=np.load(raw_map_path) if raw_map_path.exists() else None
for k,(a,b) in d['ranges'].items():
    if not a<=p[k]<=b:raise ValueError(k+' outside calibrated range')
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def mat(name,color,rough=.5,metal=0):
    m=bpy.data.materials.new(name);m.use_nodes=True;bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough;bs.inputs['Metallic'].default_value=metal;m.diffuse_color=(*color,1);material[name]=m;return m
skin=mat('skin_warm',(0.57,.386,.326),.61); lip=mat('lip_rose',(.355,.125,.115),.42); inner=mat('oral_dark',(.06,.012,.014),.65); ivory=mat('teeth',(.78,.73,.65),.37)
sclera=mat('sclera',(.82,.79,.74),.32); iris=mat('iris_slate',(.09,.18,.26),.38); pupil=mat('pupil',(.008,.012,.015),.26); ink=mat('lash_brow',(.106,.075,.065),.6)
gold=mat('antique_gold',(.48,.33,.16),.30,.78); dark=mat('ribbon_navy',(.025,.035,.075),.57); gem=mat('moonstone',(.34,.43,.52),.22,.32)
hair=mat('silver_hair',p['hair_color'],.43); bs=hair.node_tree.nodes.get('Principled BSDF')
if 'Anisotropic IOR Level' in bs.inputs:bs.inputs['Anisotropic IOR Level'].default_value=.48
elif 'Anisotropic' in bs.inputs:bs.inputs['Anisotropic'].default_value=.48
# Vertex-color inputs allow physically rendered strand and skin shading; no lighting baked from reference.
for m in (skin,hair,iris,sclera,lip):
    n=m.node_tree.nodes.new('ShaderNodeVertexColor');n.layer_name='Color';m.node_tree.links.new(n.outputs['Color'],m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'])
def smooth_interp(xs,ys,x):
    xs=np.asarray(xs);ys=np.array(ys);j=np.clip(np.searchsorted(xs,x)-1,0,len(xs)-2);t=(x-xs[j])/(xs[j+1]-xs[j]);j0=np.maximum(j-1,0);j3=np.minimum(j+2,len(xs)-1)
    m0=(ys[j+1]-ys[j0])/(xs[j+1]-xs[j0]);m1=(ys[j3]-ys[j])/(xs[j3]-xs[j]);dt=xs[j+1]-xs[j]
    return (2*t**3-3*t*t+1)*ys[j]+(t**3-2*t*t+t)*dt*m0+(-2*t**3+3*t*t)*ys[j+1]+(t**3-t*t)*dt*m1
s=np.array(d['head_sections'])
def profile(z):
    return tuple(smooth_interp(s[:,0],s[:,i],np.clip(z,s[0,0],s[-1,0])) for i in (1,2,3))
def g(x,z,cx,cz,sx,sz):return math.exp(-.5*((x-cx)/sx)**2-.5*((z-cz)/sz)**2)
def raw_surface(z,a):
    w,dep,cy=profile(z);x=w*math.sin(a)
    # face is a broad cheek plane, chin and cranium rounder.
    c=math.cos(a); y=cy+dep*(math.copysign(abs(c)**.62,c) if c>0 else c)
    if c>0:
        f=c**2
        # eye sockets recessed, zygomatic planes and mouth mound continuous with head.
        y+=f*(-.009*(g(x,z,.033,.105,.019,.012)+g(x,z,-.033,.105,.019,.012))
         +.0035*(g(x,z,.043,.076,.021,.017)+g(x,z,-.043,.076,.021,.017))
         +p['nose_projection']*(.010*g(x,z,0,.095,.010,.027)+.019*g(x,z,0,.062,.010,.010)+.005*(g(x,z,.009,.057,.005,.006)+g(x,z,-.009,.057,.005,.006)))
         +.004*g(x,z,0,.035,.023,.010)-.003*g(x,z,0,.019,.023,.005))
    return np.array([x,y,z])
def transform(v):
    v=np.array(v,float).copy(); z=v[...,2]; t=np.clip((-z-.008)/.05,0,1);v[...,0]*=p['head_width']*(1+(p['neck_width']-1)*t);v[...,1]*=p['head_depth'];v[...,2]*=p['head_height'];return v
def face(x,z):
    w,_,_=profile(z);return raw_surface(z,math.asin(np.clip(x/w,-.999,.999)))[1]
def obj(name,group,verts,faces,m,colors=None,uv=None):
    verts=np.asarray(verts); raw=verts.copy()
    # Optional group-specific variation around the first measured/declared attachment.
    pivot=group_pivots.setdefault(group, np.array(anchors.get(group,transform(raw[0]))))
    verts=transform(verts)
    override=d.get('group_overrides',{}).get(group,{})
    if override:
        if group=='skin':raise ValueError('use head parameters for continuous skin')
        sc=np.array(override.get('scale',[1,1,1]),float);tr=np.array(override.get('translation_m',[0,0,0]),float);rot=np.array(override.get('rotation_deg',[0,0,0]),float)
        if np.any(sc<.8) or np.any(sc>1.25) or np.any(abs(tr)>.02) or np.any(abs(rot)>20):raise ValueError('group override outside provisional range')
        from mathutils import Euler
        R=np.array(Euler(tuple(np.deg2rad(rot)),'XYZ').to_matrix());verts=(R@((verts-pivot)*sc).T).T+pivot+tr
    if head_bvh is not None and group in {'crown','fringe','temple_right','temple_left','side_right','side_left','back_hair','nape','braid_right','braid_left'}:
        count=0;max_move=0.
        # static clearance in real mesh coordinates. Root contact is permitted but no deep penetration.
        for i,v in enumerate(verts):
            loc,n,_,dist=head_bvh.find_nearest(Vector(v))
            if loc is None:continue
            signed=(Vector(v)-loc).dot(n)
            if signed<-.0003:
                new=np.array(loc+n*.00025);max_move=max(max_move,float(np.linalg.norm(new-v)));verts[i]=new;count+=1
        fit_stats[name]={'corrected_vertices':count,'max_move_m':max_move}
    me=bpy.data.meshes.new(name);me.from_pydata(verts.tolist(),[],faces);me.update()
    bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
    ob=bpy.data.objects.new(name,me);bpy.context.collection.objects.link(ob);me.materials.append(m);ob['master_group']=group;groups.setdefault(group,[]).append(ob);meshes.append(ob)
    for poly in me.polygons:poly.use_smooth=True
    if colors is None and m==skin:colors=[skincolor(v) for v in raw]
    if colors is None and m==lip:colors=[(.355,.125,.115)]*len(verts)
    if colors is not None:
        co=me.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='POINT')
        co.data.foreach_set('color',np.column_stack([np.asarray(colors),np.ones(len(verts))]).astype(np.float32).ravel())
    if uv is not None:
        layer=me.uv_layers.new(name='UVMap')
        for poly in me.polygons:
            for j in poly.loop_indices:layer.data[j].uv=uv[me.loops[j].vertex_index]
    return ob
def observed(x,z,default):
    if raw_map is None:return np.asarray(default)
    px=int(np.clip((238-x/.00057)/2,0,raw_map.shape[1]-1));py=int(np.clip((400-z/.00057)/2,0,raw_map.shape[0]-1))
    return raw_map[py,px]
def skincolor(v):
    x,y,z=v; base=np.array([.57,.386,.326]);cheek=(g(x,z,.044,.073,.023,.019)+g(x,z,-.044,.073,.023,.019))*max(0,min(1,y/.06))
    color=base+cheek*np.array([.022,-.02,-.014])+np.array([.018,.016,.015])*g(x,z,0,.13,.065,.04)
    if skin_map is not None and z>=-.004:
        px=int(np.clip((238-x/.00057)/2,0,skin_map.shape[1]-1));py=int(np.clip((400-z/.00057)/2,0,skin_map.shape[0]-1))
        # blend only on face-facing surface; side/back remain separate procedural skin.
        b=np.clip((y-.012)/.045,0,.72)
        color=color*(1-b)+skin_map[py,px]*b
    return np.clip(color,0,1)
# actual measured head: dense continuous ring surface; nose and eye sockets sculpted into it.
N=168;M=150;zs=np.linspace(s[0,0],s[-1,0],M); aa=np.linspace(-math.pi,math.pi,N,endpoint=False)
vv=[raw_surface(z,a) for z in zs for a in aa]
ff=[[i*N+j,i*N+(j+1)%N,(i+1)*N+(j+1)%N,(i+1)*N+j] for i in range(M-1) for j in range(N)]
ff.extend([list(range(N-1,-1,-1)),list(range((M-1)*N,M*N))])
head=obj('skin_continuous','skin',vv,ff,skin,[skincolor(v) for v in vv],[(j/N,i/(M-1)) for i in range(M) for j in range(N)])
# Obtain real generated mesh dimensions before generating hair; head attachment uses its measured vertex rings, not an ellipsoid.
head_bvh=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
head_grid=np.asarray(vv).reshape(M,N,3)
head_array=np.array([v.co[:] for v in head.data.vertices]);head_measure={'sha256_geometry':hashlib.sha256(head_array.tobytes()).hexdigest(),'bounds_m':[head_array.min(0).tolist(),head_array.max(0).tolist()],'crown_m':head_array[head_array[:,2].argmax()].tolist(),'rings':M,'ring_vertices':N}
def head_at(z,a):
    # sample continuous measured surface before final transform, using actual mesh's original ring vertices.
    iz=np.clip(np.searchsorted(zs,z)-1,0,M-2);u=(z-zs[iz])/(zs[iz+1]-zs[iz]);q=(a+math.pi)%(2*math.pi)/(2*math.pi)*N;j=int(q)%N;t=q-int(q)
    arr=head_grid
    return (1-u)*((1-t)*arr[iz,j]+t*arr[iz,(j+1)%N])+u*((1-t)*arr[iz+1,j]+t*arr[iz+1,(j+1)%N])
def curve(points,count):
    pts=np.asarray(points,float); t=np.linspace(0,1,len(pts)); q=np.linspace(0,1,count)
    return np.column_stack([smooth_interp(t,pts[:,i],q) for i in range(3)])
def sweep(name,group,points,w,th,m,steps=46,sides=12,strand=False):
    root_points.setdefault(group,[]).append(transform(points[0]).tolist());path=curve(points,steps);t=np.linspace(0,1,steps);w=np.asarray(w if hasattr(w,'__len__') else [w,w],float);th=np.asarray(th if hasattr(th,'__len__') else [th,th],float)
    ww=np.interp(t,np.linspace(0,1,len(w)),w);tt=np.interp(t,np.linspace(0,1,len(th)),th)
    if strand and head_bvh is not None:
        for i,v in enumerate(path):
            world=transform(v);loc,n,_,dist=head_bvh.find_nearest(Vector(world))
            if loc is None:continue
            signed=(Vector(world)-loc).dot(n);clearance=.0005+min(ww[i],tt[i])*.45
            if signed<clearance:
                delta=np.asarray(n)*(clearance-signed);z=world[2]/p['head_height'];neck_factor=1+(p['neck_width']-1)*np.clip((-z-.008)/.05,0,1)
                path[i]+=delta/np.array([p['head_width']*neck_factor,p['head_depth'],p['head_height']])
    
    tangent=np.gradient(path,axis=0);tangent/=np.linalg.norm(tangent,axis=1)[:,None]
    verts=[];cols=[];uv=[];axis=None
    for i,(v,dir) in enumerate(zip(path,tangent)):
        preferred=np.cross(dir,[0,1,0])
        if axis is None or np.linalg.norm(axis-dir*np.dot(axis,dir))<.1:axis=preferred if np.linalg.norm(preferred)>.01 else np.cross(dir,[1,0,0])
        axis=axis-dir*np.dot(axis,dir);axis/=np.linalg.norm(axis);normal=np.cross(dir,axis)
        for j in range(sides):
            a=2*math.pi*j/sides;verts.append(v+axis*math.cos(a)*ww[i]/2+normal*math.sin(a)*tt[i]/2);uv.append((j/sides,t[i]))
            if strand:
                # longitudinal color variation, same direction as clump geometry.
                f=.81+.19*math.cos(3*a+0.3*math.sin(4*t[i]))+.07*math.sin(7*a+2*t[i]);f*=.86+.22*math.sin(math.pi*t[i])+.10*t[i]
                cols.append(np.clip(np.array(p['hair_color'])*f,0,1))
    faces=[[i*sides+j,i*sides+(j+1)%sides,(i+1)*sides+(j+1)%sides,(i+1)*sides+j] for i in range(steps-1) for j in range(sides)]
    faces.extend([list(range(sides-1,-1,-1)),list(range((steps-1)*sides,steps*sides))])
    return obj(name,group,verts,faces,m,cols if strand else None,uv)
def ell(name,group,c,r,m,steps=36,seg=48,color=None):
    vs=[];uv=[];fs=[]
    for i in range(1,steps):
        a=math.pi*i/steps
        for j in range(seg):
            b=2*math.pi*j/seg;vs.append(np.array(c)+np.array(r)*[math.sin(a)*math.cos(b),math.sin(a)*math.sin(b),math.cos(a)]);uv.append((j/seg,i/steps))
    top=len(vs);vs.append(np.array(c)+[0,0,r[2]]);uv.append((.5,0));bottom=len(vs);vs.append(np.array(c)-[0,0,r[2]]);uv.append((.5,1))
    for i in range(steps-2):
        for j in range(seg):fs.append([i*seg+j,i*seg+(j+1)%seg,(i+1)*seg+(j+1)%seg,(i+1)*seg+j])
    for j in range(seg):fs.extend([[top,j,(j+1)%seg],[bottom,(steps-2)*seg+(j+1)%seg,(steps-2)*seg+j]])
    return obj(name,group,vs,fs,m,[color]*len(vs) if color else None,uv)
# Eyes: almond aperture geometry following facial surface; separate iris disk and upper/lower eyelid edges.
for sign,side in [(1,'right'),(-1,'left')]:
    gx=(.0368 if sign>0 else -.0308)*p['eye_spacing'];gz=.105;ew=.0142*p['eye_width'];eh=.0068*p['eye_height'];group='eye_'+side
    anchors[group]=transform([gx,face(gx,gz),gz]).tolist()
    def eye_point(u,v):
        x=gx+u*ew;z=gz+v*eh+sign*u*.0016;y=face(x,z)+.0007+.0043*max(0,1-u*u-v*v)
        return [x,y,z]
    # radial almond, closed with back surface, independently replaceable.
    verts=[eye_point(0,0)];faces=[]
    for i in range(1,13):
        r=i/12
        for j in range(64):
            a=2*math.pi*j/64;u=r*math.cos(a);v=r*math.sin(a)*(1-.28*abs(u));verts.append(eye_point(u,v))
    for j in range(64):faces.append([0,1+j,1+(j+1)%64])
    for i in range(11):
        for j in range(64):faces.append([1+i*64+j,1+i*64+(j+1)%64,1+(i+1)*64+(j+1)%64,1+(i+1)*64+j])
    faces.append(list(range(1+11*64,1+12*64))[::-1]);obj('sclera_'+side,group,verts,faces,sclera,[observed(v[0],v[2],(.6,.56,.52)) for v in verts])
    # Iris layered radial mesh, clipped within eye aperture; textured via radial vertex color.
    R=.0057; vs=[[gx,eye_point(0,0)[1]+.0007,gz]]; cols=[[.008,.012,.018]];fs=[]
    for i in range(1,19):
        r=i/18
        for j in range(96):
            a=2*math.pi*j/96; x=gx+R*r*math.cos(a);z=gz+R*r*math.sin(a);v=(z-gz-sign*(x-gx)/ew*.0016)/eh;u=(x-gx)/ew;y=eye_point(u,v)[1]+.0007
            vs.append([x,y,z]); f=.7+.25*math.sin(j*1.92)+.12*math.sin(j*.77+i*.31)
            cols.append([.007,.010,.014] if r<.39 else (np.array([.045,.085,.145])*f*(.38 if r>.88 else 1)).clip(0,1).tolist())
    for j in range(96):fs.append([0,1+j,1+(j+1)%96])
    for i in range(17):
        for j in range(96):fs.append([1+i*96+j,1+i*96+(j+1)%96,1+(i+1)*96+(j+1)%96,1+(i+1)*96+j])
    obj('iris_pupil_'+side,group,vs,fs,iris,cols)
    for upper in [True,False]:
        pts=[eye_point(u,(1 if upper else -1)*math.sqrt(max(0,1-u*u))*(1-.28*abs(u))) for u in np.linspace(-1,1,25)]
        sweep(('upper' if upper else 'lower')+'_lid_'+side,group,pts,[.0007,.0020,.0008],[.0007,.0014,.0006],skin,steps=38)
        if upper:
            pts=np.array(pts);pts[:,1]+=.0011
            sweep('lash_line_'+side,'lash_'+side,pts,[.0004,.0018,.00025],[.0004,.0012,.00025],ink,steps=36)
            for j in range(11):
                v=pts[3+j*2]; sweep('lash_'+side+'_'+str(j),'lash_'+side,[v,v+[sign*.001,.0008,.0012],v+[sign*.002,.0014,.0024]],[.00038,.00025,.00005],[.00038,.00025,.00005],ink,steps=8,sides=6)
    browpts=[]
    for u in np.linspace(-1,1,10):
        x=gx+ew*1.16*u;z=.129+.004*(1-u*u)-sign*u*.0015;browpts.append([x,face(x,z)+.001,z])
    sweep('brow_'+side,'brow_'+side,browpts,[.0008,.0043,.003,.0006],[.0006,.001,.0007],ink,steps=44)
    # Ears: nested helix, antihelix and dark concha, not single ellipsoid only.
    ex=sign*.069;ec=[ex,-.002,.077]
    ell('ear_body_'+side,'ear_'+side,ec,[.008,.013,.022],skin,color=[.53,.32,.28])
    pts=[[ex+sign*.006,-.002+.011*math.sin(a),.077+.020*math.cos(a)] for a in np.linspace(0,2*math.pi,25)]
    sweep('helix_'+side,'ear_'+side,pts,[.0030,.0032],[.003,.003],skin,steps=60)
    ell('concha_'+side,'ear_'+side,[ex+sign*.006,.002,.076],[.0018,.0065,.010],lip)
    sweep('antihelix_'+side,'ear_'+side,[[ex+sign*.007,-.003,.065],[ex+sign*.009,.002,.076],[ex+sign*.008,-.003,.087]],[.0018,.003,.001],[.0018,.002,.001],skin)
# nostril regions and split lips with continuous skin underneath.
for sign in [-1,1]:
    x=sign*.0087;z=.055;ell('nostril_'+str(sign),'skin',[x,face(x,z)+.0001,z],[.0034,.0010,.00145],inner)
mw=.022*p['lip_width'];mz=.036
for sign,name in [(1,'lip_upper'),(-1,'lip_lower')]:
    vs=[];fs=[]
    for i,u in enumerate(np.linspace(-1,1,86)):
        x=u*mw;shape=max(0,1-u*u)**.75;mid=mz+.0009*(math.exp(-((u-.28)/.22)**2)+math.exp(-((u+.28)/.22)**2))-.001*abs(u)
        for j,v in enumerate(np.linspace(0,1,14)):
            arc=(.0048 if sign>0 else .0065)*p['lip_volume']*shape
            z=mid+sign*v*arc;y=face(x,z)+.0007+.0030*shape*math.sin(math.pi*v);vs.append([x,y,z])
    for i in range(85):
        for j in range(13):fs.append([i*14+j,i*14+j+1,(i+1)*14+j+1,(i+1)*14+j])
    obj(name,name,vs,fs,lip,[observed(v[0],v[2],(.355,.125,.115)) for v in vs])
sweep('mouth_seam','oral',[[-mw,face(-mw,mz)+.001,mz],[0,face(0,mz)+.001,mz],[mw,face(mw,mz)+.001,mz]],[.0004,.00085,.0004],[.0004,.0008,.0004],inner,steps=36)
# Internal provisional dental and tongue components, hidden in closed mouth.
for upper in [True,False]:
    for i in range(10):
        x=(i-4.5)*.0034;ell(('upper' if upper else 'lower')+'_tooth_'+str(i),'oral',[x,.043-.004*(x/.016)**2,.039 if upper else .032],[.00165,.0027,.0025],ivory,steps=12,seg=16)
ell('tongue','oral',[0,.034,.029],[.017,.021,.0045],lip,steps=20,seg=24)
# Hair is fitted from sampled head mesh; crown cap follows measured ring points.
def hs(z,a,offset=.0035):
    v=head_at(z,a);n=np.array([math.sin(a),math.cos(a),.1+max(0,z-.14)*8]);n/=np.linalg.norm(n);return v+offset*p['hair_volume']*n
def hairline(a):
    a=abs((a+math.pi)%(2*math.pi)-math.pi)
    return np.interp(a,[0,.35,.85,1.4,1.9,math.pi],[.156,.151,.121,.094,.019,-.012])
cv=[];cf=[];cc=[];cuv=[]
for i,t in enumerate(np.linspace(0,1,50)):
    for j,a in enumerate(np.linspace(-math.pi,math.pi,112,endpoint=False)):
        z=hairline(a)+(0.222-hairline(a))*t;v=hs(z,a,.0045);cv.append(v);cc.append(np.array(p['hair_color'])*(.79+.14*math.sin(j*1.25)+.07*math.sin(j*.41)));cuv.append((j/112,t))
for i in range(49):
    for j in range(112):cf.append([i*112+j,i*112+(j+1)%112,(i+1)*112+(j+1)%112,(i+1)*112+j])
cf.append(list(range(49*112,50*112)));obj('scalp_fitted','crown',cv,cf,hair,cc,cuv)
# Curved crown clumps radiating from off-centre part; each root follows sampled skull.
for i,a in enumerate(np.linspace(-math.pi,math.pi,32,endpoint=False)):
    zz=np.linspace(.216,hairline(a)+.006,8);pts=[hs(z,a+(.38*math.sin(math.pi*k/7)+.28*(1-k/7)),.0060) for k,z in enumerate(zz)]
    sweep('crown_lock_%02d'%i,'crown',pts,[.002,.011,.014,.009,.001],[.001,.003,.003,.001],hair,steps=44,sides=12,strand=True)
# swept fringe measured from front crop: root near part, diagonal left fall, smaller right lock.
def front_xyz(px,py,offset):
    x=(238-px)*.00057;z=(400-py)*.00057;w,_,_=profile(z);x=float(np.clip(x,-w*.985,w*.985));return [x,face(x,z)+offset,z]
for side in [1,-1]:
    for i in range(10 if side==1 else 7):
        if side==1:
            xy=[[259-i*2,24+i*2],[235-i*4,80+i*2],[219-i*6,127+i*3],[177-i*5,181+i*3],[143-i*4,221+i*4],[107-i*2,251+i*3]]
        else:
            xy=[[260+i*2,25+i*2],[286+i*4,77+i*2],[309+i*4,124+i*3],[331+i*3,173+i*3],[341+i*2,218+i*3],[350+i,253+i*2]]
        pts=[front_xyz(x,y,.0068+.0018*math.sin(k*math.pi/5)) for k,(x,y) in enumerate(xy)]
        sweep('fringe_%s_%02d'%(side,i),'fringe',pts,[.001,.009,.014,.010,.004,.0004],[.001,.004,.004,.002,.001,.0003],hair,steps=60,sides=14,strand=True)
# Temple strands and side panels are independent and their lengths vary below chin.
def length_z(z):return z if z>0 else z*p['hair_length']
for sign,side in [(1,'right'),(-1,'left')]:
    for i in range(5):
        x=sign*(.060+i*.0028); pts=[[sign*.052,.053,.144],[x,.046,.095],[x+sign*.005,.038,.04],[x+sign*.006,.042,-.015],[sign*(.075+i*.004),.036,length_z(-.092-i*.010)]]
        sweep('temple_'+side+'_'+str(i),'temple_'+side,pts,[.003,.009,.006,.003,.0004],[.001,.004,.003,.002,.0004],hair,strand=True,steps=70)
    for i in range(9):
        x=sign*(.054+i*.004); pts=[[sign*.053,-.024-i*.002,.123],[x,-.024-i*.004,.065],[x*1.05,-.033-i*.003,-.012],[x*1.12,-.030-i*.003,length_z(-.10)],[x*1.25,-.045-i*.003,length_z(-.24-i*.012)],[x*1.12,-.053-i*.003,length_z(-.36-i*.006)]]
        sweep('side_'+side+'_'+str(i),'side_'+side,pts,[.004,.013,.017,.013,.008,.0005],[.002,.007,.008,.006,.004,.0005],hair,strand=True,steps=78)
# Back long waves with distinct ribbon-shaped clumps, not a single sheet.
for i in range(30):
    u=(i-14.5)/14.5; x=u*.066; layer=i%3; a=math.pi-u*.72;root=hs(.13-layer*.014,a,.007)
    pts=[root,[x,-.088-layer*.004,.055],[x*1.04,-.093-layer*.010,-.016],[x*1.12+.006*math.sin(i),-.109-layer*.012,length_z(-.10)],[x*1.32-.010*math.sin(i),-.123-layer*.014,length_z(-.22)],[x*1.50+.012*math.sin(i),-.132-layer*.015,length_z(-.35)],[x*1.40-.014*math.sin(i),-.122-layer*.015,length_z(-.45+.043*abs(u))],[x*1.29,-.114-layer*.015,length_z(-.50+.060*abs(u)+.014*layer)]]
    sweep('back_lock_%02d'%i,'back_hair',pts,[.003,.013,.020,.017,.016,.013,.007,.0004],[.002,.008,.008,.007,.006,.005,.002,.0003],hair,strand=True,steps=90,sides=14)
for i in range(12):
    u=(i-5.5)/5.5;x=u*.04
    pts=[[x,-.065,.028],[x*1.1,-.068,-.004],[x*1.2,-.065,length_z(-.06)],[x*1.45,-.073,length_z(-.15)],[x*1.8,-.084,length_z(-.26)]]
    sweep('nape_%02d'%i,'nape',pts,[.005,.012,.012,.008,.0007],[.003,.006,.006,.004,.0004],hair,strand=True,steps=60)
# Braided bands: 3 intertwined authored strands following each curved band around skull.
for sign,side in [(1,'right'),(-1,'left')]:
    center=np.array([hs(z,sign*a,.0095) for z,a in zip(np.linspace(.148,.065,13),np.linspace(.83,math.pi-.07,13))]);path=curve(center,115);tan=np.gradient(path,axis=0);tan/=np.linalg.norm(tan,axis=1)[:,None]
    for j in range(3):
        verts=[]
        for k,(v,t) in enumerate(zip(path,tan)):
            n=np.cross(t,[0,0,1]);n/=np.linalg.norm(n);b=np.cross(t,n);theta=2*math.pi*(k/114*6+j/3);verts.append(v+.0044*(math.cos(theta)*n+math.sin(theta)*b))
        sweep('braid_'+side+'_'+str(j),'braid_'+side,verts,[.003,.008,.008,.003],[.003,.007,.007,.003],hair,strand=True,steps=130,sides=12)
# Clasp: radial ornament with central gemstone and dark twin ribbons, separate from hair.
c=np.array([0,-.104,.064])
for i in range(8):
    a=i*math.pi/4; vec=np.array([math.sin(a),0,math.cos(a)]);side=np.array([math.cos(a),0,-math.sin(a)])
    pts=[c,c+vec*.009+side*.003,c+vec*.019,c+vec*.009-side*.003,c]
    sweep('clasp_ray_%d'%i,'clasp',pts,[.0016,.0022,.0012,.0022,.0016],[.001,.0015,.001,.0015,.001],gold,steps=24,sides=8)
ell('clasp_core','clasp',c+[0,-.002,0],[.006,.004,.007],gem,steps=24,seg=32)
for sign in [1,-1]:
    pts=[c+[sign*.005,.003,-.009],c+[sign*.013,-.004,-.032],c+[sign*.025,-.004,-.064],c+[sign*.031,0,-.084]]
    sweep('ribbon_'+str(sign),'ribbon',pts,[.012,.020,.019,.010],[.0014,.0015,.0013,.0008],dark,steps=42,sides=10)
for sign,side in [(1,'right'),(-1,'left')]:
    c=[sign*.076,.002,.054]
    ell('earring_stud_'+side,'earring_'+side,c,[.0025,.0025,.003],gold,steps=20,seg=24)
    for i in range(4):
        z=.050-i*.006;pts=[[sign*.076+.0015*math.sin(a),.003,z+.003*math.cos(a)] for a in np.linspace(0,2*math.pi,15)]
        sweep('chain_'+side+str(i),'earring_'+side,pts,.00065,.00065,gold,steps=24,sides=8)
    ell('earring_drop_'+side,'earring_'+side,[sign*.076,.003,.024],[.0025,.002,.006],gem,steps=20,seg=24)
# Export each master group and complete assembled head, detached hair and bald base.
def export(name,objects):
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:ob.select_set(True)
    path=out/name;bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,export_vertex_color='ACTIVE')
    return {'bytes':path.stat().st_size,'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
partdir=out/'parts';partdir.mkdir(exist_ok=True)
for group,obs in groups.items():
    coords=np.concatenate([np.array([v.co[:] for v in ob.data.vertices]) for ob in obs])
    bound=[coords.min(0).tolist(),coords.max(0).tolist()];dim=(coords.max(0)-coords.min(0)).tolist()
    root=anchors.get(group,group_pivots[group].tolist())
    audit[group]={'mesh_count':len(obs),'bbox_m':bound,'dimensions_m':dim,'attachment_m':root,'attachment_kind':'eye anatomical center' if group in anchors else 'first base vertex; provisional','sweep_roots_m':root_points.get(group,[]),'rotation_deg':[0,0,0],'scale':[1,1,1],'file':str('parts/'+group+'.glb'),**export('parts/'+group+'.glb',obs)}
hairgroups={'crown','fringe','temple_right','temple_left','side_right','side_left','back_hair','nape','braid_right','braid_left','clasp','ribbon'}
bald=[o for k,obs in groups.items() if k not in hairgroups and not k.startswith('earring') for o in obs]
wig=[o for k,obs in groups.items() if k in hairgroups for o in obs]
files={'assembled':export('reina_head_master.glb',meshes),'bald':export('reina_bald_master.glb',bald),'wig':export('reina_wig_master.glb',wig)}
# Audit actual evaluated mesh geometry and reimport GLB.
tri=0; invalid=0; open_edges=0;nonmanifold=0
for ob in meshes:
    me=ob.data;me.calc_loop_triangles();tri+=len(me.loop_triangles)
    invalid+=sum(not np.isfinite(v.co[:]).all() for v in me.vertices)
    bm=bmesh.new();bm.from_mesh(me);open_edges+=sum(e.is_boundary for e in bm.edges);nonmanifold+=sum(len(e.link_faces)>2 for e in bm.edges);bm.free()
manifest={'schema':d['schema'],'status':'candidate_only','source':d['source'],'coordinate':d['coordinate'],'observations_px':d['observations_px'],'params':p,'ranges':d['ranges'],'head_measure':head_measure,'groups':audit,'files':files,'triangles':tri,'mesh_count':len(meshes),'invalid_vertices':invalid,'boundary_edges':open_edges,'nonmanifold_edges_gt2faces':nonmanifold,'fit_correction':fit_stats,'notes':['open eye/iris/lip and scalp surfaces intentionally present; topology and collisions not approved','nose, eyelid and neck continuity are logical regions of skin; full independent morphs not implemented','position anchors for generic groups provisional, not validated joints','manual pixel landmarks, hidden anatomy estimated','no automatic registration or mobile acceptance']}
(out/'assembly_dimensions.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(out/'head_master.blend'))
# actual GLB reload; render imported geometry to verify same asset
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
bpy.ops.import_scene.gltf(filepath=str(out/'reina_head_master.glb'))
imported=[o for o in bpy.context.scene.objects if o.type=='MESH']; rt=0
for o in imported:o.data.calc_loop_triangles();rt+=len(o.data.loop_triangles)
manifest['roundtrip_triangles']=rt;manifest['roundtrip_mesh_count']=len(imported);(out/'assembly_dimensions.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
if rt!=tri:raise RuntimeError('triangle count changed on import')
if '--no-render' in args:sys.exit(0)
scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=32;scene.cycles.use_denoising=False
scene.render.resolution_x=500;scene.render.resolution_y=650;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.world.color=(.22,.22,.22)
scene.view_settings.view_transform='AgX'
camd=bpy.data.cameras.new('review');camd.type='ORTHO';camd.ortho_scale=.77;cam=bpy.data.objects.new('camera',camd);scene.collection.objects.link(cam);scene.camera=cam
for name,pos,power,size in [('key',(.40,.60,.65),18,.75),('fill',(-.6,.4,.23),12,.75),('rim',(0,-.45,.50),24,.6)]:
    ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.size=size;o=bpy.data.objects.new(name,ld);scene.collection.objects.link(o);o.location=pos;o.rotation_euler=(Vector((0,0,.03))-o.location).to_track_quat('-Z','Y').to_euler()
review=out/'review';review.mkdir(exist_ok=True)
for name,axis in [('front',(0,1,0)),('right',(1,0,0)),('back',(0,-1,0)),('left',(-1,0,0)),('crown',(0,0,1)),('threequarter',(1,1,0))]:
    target=Vector((0,0,-.13));cam.location=target+Vector(axis).normalized()*1.3;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(review/(name+'.png'));bpy.ops.render.render(write_still=True)
camd.ortho_scale=.32;target=Vector((0,0,.095));cam.location=target+Vector((0,1,0))*1.3;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(review/'face.png');bpy.ops.render.render(write_still=True)
print('MASTER',tri,rt,len(meshes),len(groups))
