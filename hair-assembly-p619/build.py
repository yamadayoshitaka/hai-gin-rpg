"""P619 additive modular fit. Blender world: X right, Y rear, Z up."""
import bpy, bmesh, math, sys, json, hashlib, shutil
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import sin,cos,pi
raw,base,out=map(lambda s:Path(s).resolve(),sys.argv[sys.argv.index('--')+1:]);out.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def imp(p):
    old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(p))
    return [o for o in bpy.data.objects if o not in old]
def export(obs,p):
    bpy.ops.object.select_all(action='DESELECT')
    for o in obs:o.select_set(True)
    bpy.context.view_layer.objects.active=obs[0]
    bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',use_selection=True,export_animations=False,export_extras=True)
    assert p.stat().st_size>1000
def points(obs):return [o.matrix_world@v.co for o in obs if o.type=='MESH' for v in o.data.vertices]
def tree(obs):
    vs=[];fs=[]
    for o in obs:
        if o.type!='MESH':continue
        start=len(vs);vs.extend(o.matrix_world@v.co for v in o.data.vertices)
        fs.extend(tuple(start+i for i in f.vertices) for f in o.data.polygons)
    return BVHTree.FromPolygons(vs,fs)
head=imp(base/'altea-skinhead.glb');old=imp(base/'altea-hair.glb')
skin=[o for o in head if o.type=='MESH' and 'skin' in o.name.lower()]
assert skin
P=points(skin);lo=Vector(tuple(min(v[i] for v in P) for i in range(3)));hi=Vector(tuple(max(v[i] for v in P) for i in range(3)))
H=hi.z-lo.z;W=hi.x-lo.x;D=hi.y-lo.y;cx=(hi.x+lo.x)/2;cy=(hi.y+lo.y)/2
assert H>0 and .2<W/H<1.8 and .2<D/H<1.8
skull=tree(skin);obstacle=tree(head)
origin=Vector((cx,cy,hi.z-.34*H))
def surface(a,t):
    # a=0 forehead, pi=rear; polar from crown towards nape.
    d=Vector((sin(a)*sin(t),-cos(a)*sin(t),cos(t)))
    p,n,_,_=skull.ray_cast(origin+d*H*3,-d,H*5)
    if p is None:raise RuntimeError(f'skull sample missed {a} {t}')
    return p,d
def mat(name,col,metal=0,img=None):
    m=bpy.data.materials.new(name);m.diffuse_color=(*col,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*col,1);bs.inputs['Metallic'].default_value=metal;bs.inputs['Roughness'].default_value=.36 if metal else .52
    if img:
        im=bpy.data.images.load(str(img),check_existing=True);im.pack()
        tex=m.node_tree.nodes.new('ShaderNodeTexImage');tex.image=im;m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    return m
fiber=mat('P619 source fiber original champagne',(.65,.48,.32),img=raw/'fiber.png')
rear=mat('P619 rear original projection',(.65,.48,.32),img=raw/'11033.png')
gold=mat('P619 antique gold',(.68,.40,.13),.78);ruby=mat('P619 ruby',(.28,.008,.02),.4)
# Closed elliptical swept volumes with longitudinal UV. No single-sided hair cards.
def tube(name,centers,widths,depths,matl,source,uv_project=None):
    N=len(centers);K=12;vs=[];uvs=[]
    for i,p in enumerate(centers):
        tangent=(centers[min(i+1,N-1)]-centers[max(i-1,0)]).normalized()
        normal=(p-origin);normal-=tangent*normal.dot(tangent)
        if normal.length<1e-7:normal=tangent.cross(Vector((1,0,0)))
        if normal.length<1e-7:normal=tangent.cross(Vector((0,1,0)))
        normal.normalize();side=tangent.cross(normal).normalized()
        for j in range(K):
            a=2*pi*j/K;v=p+side*widths[i]*cos(a)+normal*depths[i]*sin(a);vs.append(v)
    vs.extend([centers[0],centers[-1]])
    faces=[]
    for i in range(N-1):
        for j in range(K):faces.append((i*K+j,i*K+(j+1)%K,(i+1)*K+(j+1)%K,(i+1)*K+j))
    for j in range(K):faces.extend([(N*K,(j+1)%K,j),(N*K+1,(N-1)*K+j,(N-1)*K+(j+1)%K)])
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],faces);mesh.update()
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    o=bpy.data.objects.new(name,mesh);bpy.context.collection.objects.link(o);mesh.materials.append(matl)
    uv=mesh.uv_layers.new(name='UVMap')
    for f in mesh.polygons:
        f.use_smooth=True
        js=[i%K for i in f.vertices if i<N*K];seam=0 in js and K-1 in js
        for li in f.loop_indices:
            i=mesh.loops[li].vertex_index
            u=(i%K)/K if i<N*K else .5
            if seam and u==0:u=1
            v=i//K/(N-1) if i<N*K else float(i==N*K+1)
            uv.data[li].uv=(u,v)
    o['source']=source;o['hidden_surface']='inferred closed volume';return o
def profile(n,start,end,thick):
    return [max(.001*H,thick*H*(.32+.68*sin(pi*(i/(n-1))**.82))*(1-(i/(n-1))**5*.90)) for i in range(n)]
def sample_curve(a0,a1,t0,t1,n,offset,wave=0):
    C=[]
    for i in range(n):
        s=i/(n-1);a=a0+(a1-a0)*s+wave*sin(pi*s);t=t0+(t1-t0)*s
        p,d=surface(a,t);C.append(p+d*H*offset)
    return C
def remove(obs):
    for o in obs:bpy.data.objects.remove(o,do_unlink=True)
def make_hair(offset,spread):
    groups={'crown-fill':[],'side-left':[],'side-right':[],'rear-locks':[]}
    # Overlapping roots fan from crown toward back/side. Parted front shape is left intact.
    for k in range(20):
        a=-pi+2*pi*(k+.5)/20
        t_end=1.18+.36*(1-cos(a))/2
        C=sample_curve(a*.65,a,.12,t_end,32,offset,.11*sin(a))
        w=[H*spread*(.30+.70*sin(pi*(i/31)*.90)) for i in range(32)]
        groups['crown-fill'].append(tube(f'p619_crown_{k:02}',C,w,[H*.014]*32,fiber,'11034; r2c4; r4c5'))
    # Side sweep follows reference arc from center part above temples towards rear braid.
    for sign,key in [(-1,'side-left'),(1,'side-right')]:
        for j in range(5):
            C=sample_curve(sign*(.42+j*.13),sign*(2.02+j*.09),.68+j*.095,1.25+j*.07,36,offset+.014+j*.001,sign*.13)
            w=profile(36,0,1,.052)
            groups[key].append(tube(f'p619_{key}_{j}',C,w,[max(H*.004,x*.31) for x in w],fiber,'r3c2' if sign<0 else 'r3c3'))
    # Six visible tapered locks from 11033 / r3c5, distributed to both sides of posterior.
    profiles=json.loads((raw/'rear-profile.json').read_text())
    for j in range(6):
        side=-1 if j<3 else 1;rank=(2-j if j<3 else j-3)
        a0=pi+side*(.15+.26*rank);a1=pi+side*(.10+.48*rank)
        C=sample_curve(a0,a1,.57+rank*.10,1.66-rank*.075,40,offset+.015,side*.14)
        w=profile(40,0,1,.052 if rank==0 else .043)
        measured=profiles[j];peak=max(r['width'] for r in measured) or .1
        w=[x*(.65+.35*measured[min(len(measured)-1,round(i/39*(len(measured)-1)))]['width']/peak) for i,x in enumerate(w)]
        groups['rear-locks'].append(tube(f'p619_rear_{j}',C,w,[max(H*.003,x*.35) for x in w],fiber,'11033; 11034; r3c5'))
    return groups
def flatten(g):return [o for v in g.values() for o in v]
# Scalp coverage: same measured head rays on baseline and candidates, not image similarity.
samples=[]
for i in range(48):
    a=-pi+2*pi*(i+.5)/48
    for j in range(12):
        t=.12+j*.115
        if abs(a)<.75 and t>.86:continue
        samples.append(surface(a,t))
def coverage(obs):
    b=tree(obs);hits=0
    for p,d in samples:
        q,_,_,_=b.ray_cast(p+d*H*.30,-d,H*.302)
        hits+=q is not None
    return hits/len(samples)
def collisions(obs,fix=False):
    n=bad=0
    for o in obs:
        for v in o.data.vertices:
            p=o.matrix_world@v.co;q,no,_,_=obstacle.find_nearest(p)
            if q is None:continue
            n+=1;dist=(p-q).dot(no)
            if dist<-H*.006:
                bad+=1
                if fix:v.co=o.matrix_world.inverted()@(q+no*H*.009)
        if fix:o.data.update()
    return bad/max(1,n)
baseline=coverage(old);trials=[];best=None;score=-1
for off,wide in [(.028,.044),(.039,.052),(.050,.060)]:
    g=make_hair(off,wide);obs=flatten(g);before=collisions(obs)
    for _ in range(3):
        if collisions(obs,True)==0:break
    after=collisions(obs);cov=coverage(old+obs);s=cov-2*after-off*.35
    trials.append({'offset_head_height':off,'width_head_height':wide,'coverage':cov,'collision_before':before,'collision_after':after,'score':s})
    if s>score:
        if best:remove(flatten(best))
        best=g;score=s
    else:remove(obs)
new=flatten(best);cov=coverage(old+new);collision=collisions(new)
assert cov+1e-9>=baseline and collision<=.035,(baseline,cov,collision)
# Tiara: curved open band, five source-matched oval red gems and scrolls.
access=[]
def line(name,C,r,m,source):
    return tube(name,C,[r]*len(C),[r]*len(C),m,source)
def point(a,z,extra=0):
    p,d=surface(a,.83)
    return Vector((p.x+d.x*H*(.066+extra),p.y+d.y*H*(.066+extra),p.z+H*z))
for j,z in enumerate((.015,.045)):
    access.append(line('p619_tiara_band_'+str(j),[point(-1.5+3*i/90,z) for i in range(91)],H*.008,gold,'11025'))
def gem(name,p,sx,sy,sz):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20,ring_count=12,location=p)
    o=bpy.context.object;o.name=name;o.scale=(sx,sy,sz);o.data.materials.append(ruby);o['source']='11025 / r4c4';return o
for k,a in enumerate((-1.20,-.60,0,.60,1.20)):
    height=.12 if k==2 else .075
    center=point(a,height,.014);sx=H*(.048 if k==2 else .026);sz=sx*1.34
    access.append(gem(f'p619_tiara_ruby_{k}',center,sx,H*.015,sz))
    tangent=Vector((cos(a),sin(a),0))
    oval=[center+tangent*(sx*1.10*cos(t))+Vector((0,0,sz*1.10*sin(t))) for t in [2*pi*i/48 for i in range(49)]]
    access.append(line(f'p619_tiara_bezel_{k}',oval,H*.006,gold,'11025'))
    for sign in (-1,1):
        C=[center+tangent*(sign*sx*(1+.75*(i/24)*cos(i/24*2*pi)))+Vector((0,0,sz*(.7+.8*(i/24)*sin(i/24*2*pi)))) for i in range(25)]
        access.append(line(f'p619_tiara_scroll_{k}_{sign}',C,H*.005,gold,'11025'))
best['tiara']=access
# Independent earrings use the reference's paired red/gold drop profile.
ears=[o for o in head if o.type=='MESH' and 'ear_' in o.name.lower()]
earparts=[]
for j,o in enumerate(ears):
    ep=points([o]);p=min(ep,key=lambda v:v.z).copy();p.z-=H*.045;p.y-=H*.01
    earparts.append(gem(f'p619_earring_{j}',p,H*.022,H*.013,H*.035))
    earparts.append(line(f'p619_earring_frame_{j}',[p+Vector((H*.026*cos(i*2*pi/48),0,H*.040*sin(i*2*pi/48))) for i in range(49)],H*.005,gold,'r4c4'))
    earparts.append(line(f'p619_earring_hook_{j}',[p+Vector((0,0,H*(.04+i*.004))) for i in range(8)],H*.004,gold,'r4c4'))
if earparts:best['earrings']=earparts
def meshcheck(obs):
    count=0
    for o in obs:
        assert all(math.isfinite(c) for v in o.data.vertices for c in v.co)
        bm=bmesh.new();bm.from_mesh(o.data)
        assert all(e.is_manifold for e in bm.edges),o.name
        assert all(f.calc_area()>1e-16 for f in bm.faces),o.name
        count+=len(bm.faces);bm.free()
    return count
manifest=[]
for key,obs in best.items():
    faces=meshcheck(obs);p=out/(key+'.glb');export(obs,p)
    manifest.append({'id':'p619-'+key,'category':'accessory' if key in ('tiara','earrings') else 'hair','name':key,'file':p.name,'source':[o['source'] for o in obs if 'source' in o][:1],'nodes':[o.name for o in obs],'faces':faces,'anchor':'Altea P618 head coordinate system','scale':[1,1,1],'colorAdjustable':True,'rear':'inferred thickness, sheet-informed'})
export(old+flatten(best),out/'altea-hair.glb')
shutil.copyfile(base/'altea-skinhead.glb',out/'altea-skinhead.glb')
for name in ('fringe','braid','bun'):
    shutil.copyfile(base/(name+'.glb'),out/(name+'.glb'))
    manifest.append({'id':'p618-'+name,'category':'hair','name':name,'file':name+'.glb','source':['P618 retained'],'anchor':'original P618 standalone','colorAdjustable':True,'scale':[1,1,1]})
(out/'catalog.json').write_text(json.dumps({'schema':1,'sourceRun':49790002728,'sourceReferenceRun':49794098904,'parts':manifest},indent=2))
audit={'coverage_baseline':baseline,'coverage_candidate':cov,'coverage_samples':len(samples),'new_hair_collision_fraction':collision,'trials':trials,'head_sha256':hashlib.sha256((out/'altea-skinhead.glb').read_bytes()).hexdigest(),'baseline_hair_sha256':hashlib.sha256((base/'altea-hair.glb').read_bytes()).hexdigest(),'visual_approved':False,'metric_warning':'Coverage is scalp-ray intersection, not reference-image match. Hidden shape inferred from 10 reference views.','parts':len(manifest)}
# Re-import each independent GLB and assembly, check finite geometry.
for name in ['altea-hair']+[x['file'][:-4] for x in manifest]:
    obs=imp(out/(name+'.glb'));assert any(o.type=='MESH' for o in obs)
    assert all(math.isfinite(c) for p in points(obs) for c in p);remove(obs)
sc=bpy.context.scene;sc.render.engine='BLENDER_WORKBENCH';sc.display.shading.light='STUDIO';sc.display.shading.color_type='MATERIAL';sc.display.shading.show_cavity=True
sc.render.resolution_x=sc.render.resolution_y=640;sc.render.resolution_percentage=100;sc.render.image_settings.file_format='PNG'
camd=bpy.data.cameras.new('review');cam=bpy.data.objects.new('review',camd);sc.collection.objects.link(cam);sc.camera=cam;camd.type='ORTHO';camd.ortho_scale=H*1.65
target=Vector((cx,cy,hi.z-.40*H))
for name,d in [('front',(0,-1,0)),('left',(-1,0,0)),('right',(1,0,0)),('rear',(0,1,0)),('crown',(0,.001,1)),('front-left',(-1,-1,0)),('front-right',(1,-1,0)),('rear-left',(-1,1,0)),('rear-right',(1,1,0)),('underside',(0,.001,-1))]:
    cam.location=target+Vector(d).normalized()*H*4;cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();sc.render.filepath=str(out/(name+'.png'));bpy.ops.render.render(write_still=True)
(out/'audit.json').write_text(json.dumps(audit,indent=2))
print('P619 candidate metrics',json.dumps(audit),flush=True)
