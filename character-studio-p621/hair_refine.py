"""Generic head-fit visual hull with closed per-region meshes, plus independent GLB reuse."""
import bpy,bmesh,json,math,sys,hashlib,shutil
from pathlib import Path
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
import numpy as np
work,out=map(lambda x:Path(x).resolve(),sys.argv[sys.argv.index('--')+1:]);out.mkdir(parents=True,exist_ok=True)
req=json.loads((work/'request.json').read_text());mode=req['mode']
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
def imp(p):
    old=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(p));return [o for o in bpy.data.objects if o not in old]
def export(obs,p):
    assert obs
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
        off=len(vs);vs.extend(o.matrix_world@v.co for v in o.data.vertices);fs.extend(tuple(off+i for i in f.vertices) for f in o.data.polygons)
    return BVHTree.FromPolygons(vs,fs)
head=imp(work/'head.glb');skin=[o for o in head if o.type=='MESH' and 'skin' in o.name.lower()]
if not skin:skin=[max((o for o in head if o.type=='MESH'),key=lambda o:len(o.data.vertices))]
P=points(skin);lo=np.array([min(v[i] for v in P) for i in range(3)]);hi=np.array([max(v[i] for v in P) for i in range(3)])
dim=hi-lo;H=dim[2];assert H>1e-5 and .12<dim[0]/H<1.95 and .12<dim[1]/H<1.95,'Head only, upright glTF Y-up'
skull=tree(skin);obstacle=tree(head);bounds=[lo.tolist(),hi.tolist()]
baseline=imp(work/'baseline.glb') if (work/'baseline.glb').is_file() else []
def coverage(obs):
    if not obs:return 0.
    tr=tree(obs);origin=Vector(((lo[0]+hi[0])/2,(lo[1]+hi[1])/2,hi[2]-.30*H));hits=total=0
    for i in range(36):
        a=2*math.pi*(i+.5)/36
        for j in range(10):
            t=.10+j*.14
            if min(a,2*math.pi-a)<.7 and t>.9:continue
            d=Vector((math.sin(a)*math.sin(t),-math.cos(a)*math.sin(t),math.cos(t)))
            q,_,_,_=skull.ray_cast(origin+d*H*3,-d,H*5)
            if q is None:continue
            total+=1
            p,_,_,_=tr.ray_cast(q+d*H*.25,-d,H*.251);hits+=p is not None
    return hits/max(1,total)
def collision(obs,fix=False):
    n=bad=0
    for o in obs:
        if o.type!='MESH':continue
        inv=o.matrix_world.inverted()
        for v in o.data.vertices:
            p=o.matrix_world@v.co;q,no,_,_=obstacle.find_nearest(p)
            if q is None:continue
            n+=1
            if (p-q).dot(no)<-.007*H:
                bad+=1
                if fix:v.co=inv@(q+no*.012*H)
        if fix:o.data.update()
    return bad/max(1,n)
def png(name):
    im=bpy.data.images.load(str(work/name),check_existing=True);w,h=im.size
    a=np.empty(w*h*4,dtype=np.float32);im.pixels.foreach_get(a);return a.reshape(h,w,4)[::-1].copy()
def material():
    m=bpy.data.materials.new('Reference hair color');m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.58
    n=m.node_tree.nodes.new('ShaderNodeVertexColor');n.layer_name='Color';m.node_tree.links.new(n.outputs['Color'],bs.inputs['Base Color'])
    return m
groups={};metrics={'method':'P622 experimental surface relaxation and four-view normal-weighted color; not strand reconstruction'}
if mode!='assembly':
    stats=json.loads((work/'views.json').read_text());masks={k:png(k+'-mask.png')[:,:,0]>.5 for k in stats};colors={k:png(k+'-color.png')[:,:,:3] for k in stats}
    N=next(iter(masks.values())).shape[0];X,Y,Z=np.indices((N,N,N))
    # z increases upward, y increases rearwards. Orthographic hair-only visual hull.
    projected={'front':(N-1-Z,X),'rear':(N-1-Z,N-1-X),'left':(N-1-Z,N-1-Y),'right':(N-1-Z,Y),'crown':(Y,X)}
    votes=sum(masks[k][projected[k]].astype(np.int8) for k in masks);count=len(masks)
    # Relax only one view for four-plus references to handle inconsistent perspective.
    minvotes=count if count<4 else count-1
    base=(votes>=minvotes)
    assert base.sum()>300,'Reference views do not agree'
    center=(lo+hi)/2
    # Reference aspect governs width/height, bounded to head-fit tolerances.
    asp=stats['front']['aspect'];height=H*min(1.5,max(.62,1.12/asp*dim[0]/H))
    xspan=dim[0]*1.20;yspan=dim[1]*1.25
    boxlo=np.array([center[0]-xspan/2,center[1]-yspan/2,hi[2]+H*.075-height])
    boxhi=np.array([center[0]+xspan/2,center[1]+yspan/2,hi[2]+H*.075]);step=(boxhi-boxlo)/N
    outside=np.zeros_like(base)
    for x,y,z in np.argwhere(base):
        p=Vector(boxlo+(np.array([x,y,z])+.5)*step);q,no,_,_=obstacle.find_nearest(p)
        outside[x,y,z]=q is not None and (p-q).dot(no)>H*.007
    # Thin shell by measured head exclusion; no flat image planes.
    occupancy=base&outside
    assert occupancy.sum()>120,'No hair volume outside head'
    def iou(occ,k):
        ax={'front':1,'rear':1,'left':0,'right':0,'crown':2}[k];pr=occ.any(axis=ax)
        if k=='front':pr=pr.T[::-1]
        elif k=='rear':pr=pr.T[::-1,::-1]
        elif k=='left':pr=pr.T[::-1,::-1]
        elif k=='right':pr=pr.T[::-1]
        else:pr=pr.T
        return float(np.logical_and(pr,masks[k]).sum()/max(1,np.logical_or(pr,masks[k]).sum()))
    metrics['visual_hull_mask_iou']={k:iou(occupancy,k) for k in masks}
    metrics['unfitted_hull_mask_iou']={k:iou(base,k) for k in masks}
    # Compare two shell occupancy candidates using the same projected masks, preserving clearance.
    variants=[occupancy]
    padded=np.pad(occupancy,1);neighbor=np.zeros_like(occupancy,dtype=np.int8)
    for dx,dy,dz in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]:
        neighbor+=padded[1+dx:N+1+dx,1+dy:N+1+dy,1+dz:N+1+dz]
    variants.append(occupancy&(neighbor>=2))
    scores=[sum(iou(v,k) for k in masks)/len(masks) for v in variants];occupancy=variants[int(np.argmax(scores))];metrics['regression_scores']=scores
    # Distinct region volumes, each has closed boundary and independent mesh node.
    slots={'crown':(Z>=N*.75),'front':(Z<N*.75)&(Y<N*.33),'rear':(Z<N*.75)&(Y>N*.66),'side-left':(Z<N*.75)&(Y>=N*.33)&(Y<=N*.66)&(X<N*.5),'side-right':(Z<N*.75)&(Y>=N*.33)&(Y<=N*.66)&(X>=N*.5)}
    facespec=[((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)]),((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)])]
    m=material();fallback_color=np.median(colors['front'][masks['front']],axis=0)
    for slot,mask in slots.items():
        vox=occupancy&mask;verts=[];idx={};faces=[]
        for x,y,z in np.argwhere(vox):
            for (dx,dy,dz),corners in facespec:
                nx,ny,nz=x+dx,y+dy,z+dz
                if 0<=nx<N and 0<=ny<N and 0<=nz<N and vox[nx,ny,nz]:continue
                face=[]
                for xx,yy,zz in corners:
                    key=(int(x+xx),int(y+yy),int(z+zz))
                    if key not in idx:idx[key]=len(verts);verts.append(tuple(boxlo+np.array(key)*step))
                    face.append(idx[key])
                faces.append(face)
        if not faces:continue
        mesh=bpy.data.meshes.new('p620-'+slot);mesh.from_pydata(verts,[],faces);mesh.update()
        o=bpy.data.objects.new(mesh.name,mesh);bpy.context.collection.objects.link(o);mesh.materials.append(m)
        bm=bmesh.new();bm.from_mesh(mesh)
        # Remove tiny disconnected voxel fragments, then relax the stair-step surface.
        unseen=set(bm.verts);components=[]
        while unseen:
            v=unseen.pop();stack=[v];component=[v]
            while stack:
                a=stack.pop()
                for e in a.link_edges:
                    b=e.other_vert(a)
                    if b in unseen:unseen.remove(b);stack.append(b);component.append(b)
            components.append(component)
        limit=max(12,int(max(map(len,components))*.012))
        debris=[v for c in components if len(c)<limit for v in c]
        if debris:bmesh.ops.delete(bm,geom=debris,context='VERTS')
        for _ in range(5):
            bmesh.ops.smooth_vert(bm,verts=list(bm.verts),factor=.38,use_axis_x=True,use_axis_y=True,use_axis_z=True)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free();mesh.update()
        attr=mesh.color_attributes.new(name='Color',type='FLOAT_COLOR',domain='POINT')
        for i,v in enumerate(mesh.vertices):
            x,y,z=np.clip(((np.array(v.co)-boxlo)/step).astype(int),0,N-1)
            samples={'front':(N-1-z,x,-v.normal.y),'rear':(N-1-z,N-1-x,v.normal.y),'left':(N-1-z,N-1-y,-v.normal.x),'right':(N-1-z,y,v.normal.x)}
            accum=np.zeros(3);weight=0.
            for k,(row,col,w) in samples.items():
                if k not in colors or not masks[k][row,col]:continue
                w=max(.025,float(w))**2;accum+=colors[k][row,col]*w;weight+=w
            c=accum/weight if weight>0 else fallback_color
            attr.data[i].color=(*c,1)
        for f in mesh.polygons:f.use_smooth=True
        o['slot']=slot;o['source']=req['reference']['id'];groups[slot]=[o]
assert mode=='assembly' or groups
# Reuse independent registered GLBs with original head bounds mapped to selected head.
for part in req['parts']:
    slot=part['slot'];source=np.array(part['bounds']);assert source.shape==(2,3) and np.all(source[1]>source[0])
    if slot in groups:
        for o in groups[slot]:bpy.data.objects.remove(o,do_unlink=True)
    obs=imp(Path(part['local']));meshes=[o for o in obs if o.type=='MESH'];assert meshes
    sx=dim/(source[1]-source[0])
    for o in meshes:
        world=o.matrix_world.copy();o.parent=None;o.matrix_world=Matrix.Identity(4)
        for v in o.data.vertices:v.co=Vector(lo+(np.array(world@v.co)-source[0])*sx)
        o['slot']=slot
    groups[slot]=meshes
new=[o for obs in groups.values() for o in obs];before=collision(new)
for i in range(2):collision(new,True)
after=collision(new);assert after<=.055,after
basecov=coverage(baseline);candidate=baseline+new
cov=coverage(candidate);assert cov+1e-8>=basecov
# Exact head bytes and previous successful hair files are never overwritten.
shutil.copyfile(work/'head.glb',out/'head.glb')
parts=[]
for slot,obs in groups.items():
    file=slot+'.glb';export(obs,out/file);parts.append({'slot':slot,'file':file,'bounds':bounds})
if mode!='parts':export(candidate,out/'hair.glb')
audit={'mode':mode,'bounds':bounds,'coverage_baseline':basecov,'coverage_candidate':cov,'collision_before':before,'collision_after':after,'reference_metrics':metrics,'visual_approved':False,'note':'Normalized silhouette IoU is a mask projection score, not complete 3D accuracy.'}
for file in out.glob('*.glb'):
    if file.name=='head.glb':continue
    check=imp(file);assert any(o.type=='MESH' for o in check);assert all(math.isfinite(c) for p in points(check) for c in p)
    for o in check:bpy.data.objects.remove(o,do_unlink=True)
(out/'audit.json').write_text(json.dumps(audit,indent=2))
(out/'parts.json').write_text(json.dumps(parts,indent=2))
print('P620_AUDIT',json.dumps(audit),flush=True)
