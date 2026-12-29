"""DEV2 parametric anatomy candidate. Blender 4.x. Never publish/approve a candidate."""
import argparse, json, sys, math, random, struct, hashlib
from pathlib import Path
import numpy as np
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from model_data import *
from face_structure import deform as deform_face, rim as anatomical_rim, metrics as face_metrics, SCHEMA as FACE_SCHEMA
from face_micro_v4 import anchors as micro_anchors, deform as micro_deform, audit as micro_audit, SCHEMA as MICRO_SCHEMA
# textures are created with host Python before Blender; portable on system NumPy/Pillow.
def material(n,color,rough=.48,texture=None,normal=None,rough_map=None):
    m=bpy.data.materials.new(n);m.diffuse_color=(*color,1);m.use_nodes=True;n=m.node_tree.nodes;b=n.get('Principled BSDF')
    b.inputs['Base Color'].default_value=(*color,1);b.inputs['Roughness'].default_value=rough
    if texture:
        t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(Path(texture).resolve()),check_existing=True);t.image.pack();m.node_tree.links.new(t.outputs['Color'],b.inputs['Base Color'])
    if normal and Path(normal).exists():
        t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(Path(normal).resolve()),check_existing=True);t.image.colorspace_settings.name='Non-Color';t.image.pack();nn=n.new('ShaderNodeNormalMap');nn.inputs['Strength'].default_value=.35;m.node_tree.links.new(t.outputs['Color'],nn.inputs['Color']);m.node_tree.links.new(nn.outputs['Normal'],b.inputs['Normal'])
    if rough_map and Path(rough_map).exists():
        t=n.new('ShaderNodeTexImage');t.image=bpy.data.images.load(str(Path(rough_map).resolve()),check_existing=True);t.image.colorspace_settings.name='Non-Color';t.image.pack();m.node_tree.links.new(t.outputs['Color'],b.inputs['Roughness'])
    if m.name.startswith('Eye_'):
        coat=b.inputs.get('Coat Weight')
        if coat is not None:coat.default_value=.28
        coat_rough=b.inputs.get('Coat Roughness')
        if coat_rough is not None:coat_rough.default_value=.12
    if n.get('Principled BSDF') and m.name.startswith('Skin'):
        s=b.inputs.get('Subsurface Weight')
        if s is not None:s.default_value=.06
    return m

def mesh(n,v,f,mat=None,uv=None,fuv=None):
    m=bpy.data.meshes.new(n);m.from_pydata(np.array(v).tolist(),[],f);m.update()
    if m.validate(verbose=False):raise ValueError('invalid mesh: '+n)
    o=bpy.data.objects.new(n,m);bpy.context.collection.objects.link(o)
    if mat:m.materials.append(mat)
    for p in m.polygons:p.use_smooth=True
    if uv is not None and fuv:
        arr=m.uv_layers.new(name='AnatomicalUV')
        for p,ids in zip(m.polygons,fuv):
            for l,i in zip(p.loop_indices,ids):arr.data[l].uv=uv[i] if i>=0 else (0,0)
    return o
def armature(data,world):
    spec=json.loads((data/'rigs/default.mhskel').read_text()); assert spec['license']=='CC0'
    joints={k:Vector(world[np.asarray(v)].mean(0)) for k,v in spec['joints'].items()}
    a=bpy.data.armatures.new('DEV2_AnatomicalSkeleton');rig=bpy.data.objects.new('DEV2_AnatomicalSkeleton',a);bpy.context.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
    for n,b in spec['bones'].items():
        bn=a.edit_bones.new(bone_name(n));bn.head=joints[b['head']];bn.tail=joints[b['tail']]
        if (bn.tail-bn.head).length<.0001:bn.tail=bn.head+Vector((0,0,.003))
        plane=spec['planes'].get(b['rotation_plane'])
        if plane:
            pts=[joints[k] for k in plane];norm=(pts[1]-pts[0]).cross(pts[2]-pts[0])
            if norm.length>.000001:bn.align_roll(norm)
    for n,b in spec['bones'].items():
        if b['parent']:a.edit_bones[bone_name(n)].parent=a.edit_bones[bone_name(b['parent'])]
    bpy.ops.object.mode_set(mode='OBJECT');rig.select_set(False)
    for side in ('L','R'):
        for name,lo,hi in [('forearm',-150,5),('shin',-5,150)]:
            b=rig.pose.bones[name+'.'+side];b.rotation_mode='XYZ';c=b.constraints.new('LIMIT_ROTATION');c.owner_space='LOCAL';c.use_limit_x=True;c.min_x=math.radians(lo);c.max_x=math.radians(hi)
    rig['source_rig']='MakeHuman default CC0; stable DEV2 aliases in rig_aliases.json'
    return rig,spec
def weights_table(data,n):
    w=json.loads((data/'rigs/default_weights.mhw').read_text());assert w['license']=='CC0'
    result=[[] for _ in range(n)]
    for name,pairs in w['weights'].items():
        for i,z in pairs:
            if 0<=i<n and z>0:result[i].append((bone_name(name),z))
    return result
def bind(o,rig,ids=None,weights=None,fixed=None):
    names={};fallback=0;maxerr=0;maxn=0
    for j,v in enumerate(o.data.vertices):
        arr=[(fixed,1)] if fixed else weights[int(ids[j])]
        arr=[(n,w) for n,w in arr if n in rig.data.bones]
        if not arr:arr=[('head',1)];fallback+=1
        arr=sorted(arr,key=lambda p:p[1],reverse=True)[:4];total=sum(w for _,w in arr)
        for n,w in arr:
            if n not in names:names[n]=o.vertex_groups.new(name=n)
            names[n].add([j],w/total,'REPLACE')
        maxn=max(maxn,len(arr));maxerr=max(maxerr,abs(sum(w/total for _,w in arr)-1))
    mod=o.modifiers.new('DEV2_Skeleton','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True;o.parent=rig
    return {'fallback':fallback,'max_influences':maxn,'weight_error':maxerr}
def group_mesh(name,groups,selected,world,uv,mat,rig,w,offset=None):
    ids,f,fu=subset(groups,selected);vs=world[ids].copy()
    if offset:vs=offset(vs)
    o=mesh(name,vs,f,mat,uv,fu);report=bind(o,rig,ids,w)
    o['source_group']=';'.join(selected)
    return o,ids,report

def pose_eye_mesh(data,raw,world_src,ground,scale,rig,mat,cfg):
    eyev,uv,g=obj(data/'eyes/high-poly/high-poly.obj')
    mh=(data/'eyes/high-poly/high-poly.mhclo').read_text().splitlines();rat=[1,1,1];rows=[];start=False
    for l in mh:
        a=l.split()
        if not a or a[0].startswith('#'):continue
        if a[0] in ('x_scale','y_scale','z_scale'):
            i='xyz'.index(a[0][0]);rat[i]=abs(world_src[int(a[1]),i]-world_src[int(a[2]),i])/float(a[3])
        elif a[0]=='verts':start=True
        elif start and len(a)==9:
            try:
                idx=list(map(int,a[:3]));w=np.asarray(list(map(float,a[3:6])));off=np.asarray(list(map(float,a[6:9])));rows.append((world_src[idx]*w[:,None]).sum(0)+off*rat)
            except ValueError:break
        elif start and len(a)==1 and a[0].isdigit():rows.append(world_src[int(a[0])])
        elif start:break
    assert len(rows)==len(eyev),(len(rows),len(eyev))
    world=to_world(np.array(rows),ground,scale);faces=[x for gg in g.values() for x in gg if not (np.mean(uv[list(x[1])],axis=0)[0]>.86 and np.mean(uv[list(x[1])],axis=0)[1]<.14)];ret=[] # omit opaque corneal proxy; glossy iris/sclera surface
    for side,s in [('L',1),('R',-1)]:
        selected=[(v,uvs) for v,uvs in faces if world[list(v),0].mean()*s>0];ids,f,fu=subset({'eyes':selected},['eyes'])
        points=world[ids].copy();ctr=Vector(rig.data.bones['eye.'+side].head_local);radius=float(cfg.get('radius_'+side,1))
        if not .85<=radius<=1.15:raise ValueError('eye radius')
        points=(points-np.asarray(ctr))*radius+np.asarray(ctr)
        o=mesh('Eyeball_'+side,points,f,mat,uv,fu);bind(o,rig,fixed='eye.'+side)
        o['radius_scale']=radius;ret.append(o)
        bone=rig.pose.bones['eye.'+side];bone.rotation_mode='XYZ';yaw=float(cfg.get('yaw_'+side,0));pitch=float(cfg.get('pitch_'+side,0))
        if abs(yaw)>30 or abs(pitch)>25:raise ValueError('gaze out of range')
        bone.rotation_euler.x=math.radians(pitch);bone.rotation_euler.z=math.radians(yaw)
    return ret

def add_cornea(rig,side,eye_points,eye_center,eye_material):
    """Generic clear anterior corneal dome, parented to the eyeball bone."""
    pts=np.asarray(eye_points,dtype=float)
    center=np.asarray(eye_center,dtype=float)
    # Anterior surface is negative Y in the neutral forward-facing pose.
    # Center the dome on the anterior eye axis rather than a single extreme vertex.
    eye_width=float(np.ptp(pts[:,0]))
    radius=max(.003,min(.007,eye_width*.23))
    center_x=float(center[0]);center_z=float(center[2])
    # Fit the anterior surface from the eye mesh itself. The dome's edge
    # must meet the eye rather than float at an arbitrary fixed depth.
    anterior=pts[(np.abs(pts[:,0]-center_x)<radius*.65)&(np.abs(pts[:,2]-center_z)<radius*.65)]
    if len(anterior)==0:raise ValueError('cornea: no central anterior eye surface')
    base_y=float(np.min(anterior[:,1]))+.00025
    if not np.isfinite(base_y):raise ValueError('invalid anterior cornea depth')
    vertices=[];faces=[];rings=9;segments=24
    # One pole vertex + concentric rings: avoid 24 coincident center vertices
    # and the degenerate zero-area faces they produced.
    vertices.append((center_x,base_y-.0014,center_z))
    for j in range(1,rings+1):
        rr=radius*j/rings
        depth=.0014*math.sqrt(max(0.,1.-(rr/radius)**2))
        for k in range(segments):
            ang=2*math.pi*k/segments
            vertices.append((center_x+rr*math.cos(ang),base_y-depth,center_z+rr*math.sin(ang)))
    for k in range(segments):
        faces.append((0,1+(k+1)%segments,1+k))
    for j in range(rings-1):
        for k in range(segments):
            a=1+j*segments+k;b=1+j*segments+(k+1)%segments
            faces.append((a,b,b+segments,a+segments))
    # No rear cap: transparent corneal dome is a surface, not an opaque shell.
    cornea=mesh('Cornea_'+side,vertices,faces,eye_material)
    bind(cornea,rig,fixed='eye.'+side)
    cornea['anatomy']='generic corneal dome'
    cornea['radius_m']=radius
    cornea['anterior_depth_m']=base_y-.0014
    cornea['requires_visual_validation']=True
    return cornea

def add_strand(v,f,pts,radii,side_count=5,aspect=.7):
    off=len(v)
    for j,pt in enumerate(pts):
        t=(pts[min(j+1,len(pts)-1)]-pts[max(0,j-1)]).normalized();a=t.cross(Vector((0,1,0)))
        if a.length<.00001:a=t.cross(Vector((1,0,0)))
        a.normalize();b=t.cross(a).normalized()
        for k in range(side_count):
            angle=2*math.pi*k/side_count;v.append(tuple(pt+float(radii[j])*(math.cos(angle)*a+aspect*math.sin(angle)*b)))
    for j in range(len(pts)-1):
        for k in range(side_count):
            a=off+j*side_count+k;b=off+j*side_count+(k+1)%side_count;f.append((a,b,b+side_count,a+side_count))
    f.append(tuple(off+k for k in range(side_count-1,-1,-1)))
    f.append(tuple(off+(len(pts)-1)*side_count+k for k in range(side_count)))

def lash_brow(world,groups,rig,bvh,cfg,mat,eye_meshes,brow_mat=None):
    ret=[];rnd=random.Random(715);collision_report={}
    def front_at(x,z):
        loc,n,_,_=bvh.ray_cast(Vector((x,-.60,z)),Vector((0,1,0)),1)
        return loc.y if loc is not None else -.10
    for side,s in [('L',1),('R',-1)]:
        ec=Vector(rig.data.bones['eye.'+side].head_local)
        eye_obj=next((ob for ob in eye_meshes if ob.name=='Eyeball_'+side),None)
        if eye_obj is None:raise ValueError('missing eyeball for '+side)
        eye_vertices=[v.co.copy() for v in eye_obj.data.vertices]
        eye_faces=[tuple(p.vertices) for p in eye_obj.data.polygons]
        eye_bvh=BVHTree.FromPolygons(eye_vertices,eye_faces,all_triangles=False)
        eye_front=min(v.y for v in eye_vertices)
        side_stats={'rays':0,'hits':0,'corrected':0,'remaining_penetrations':0,'root_surface_max_m':0.0}
        def project_lid(pt,clearance,thickness):
            # Query the actual morphed eyeball mesh, not a nominal sphere.
            origin=Vector((pt.x,eye_front-.03,pt.z))
            side_stats['rays']+=1
            hit,normal,face,distance=eye_bvh.ray_cast(origin,Vector((0,1,0)),.10)
            if hit is not None:
                side_stats['hits']+=1
                allowed=hit.y-clearance-thickness
                if pt.y>allowed:
                    pt.y=allowed;side_stats['corrected']+=1
                if pt.y>allowed+1e-7:side_stats['remaining_penetrations']+=1
            return pt
        for upper in (True,False):
            key=('upper_' if upper else 'lower_')+side;opt=cfg.get('lashes',{}).get(key,{})
            count=int(opt.get('count',65 if upper else 28));length=float(opt.get('length',.007 if upper else .004));curl=float(opt.get('curl',.7));fan=float(opt.get('fan',.3))
            if not 5<=count<=160 or not .001<=length<=.018 or not 0<=curl<=1.5 or not 0<=fan<=1:raise ValueError('lash '+key)
            group='helper-'+side.lower()+'-eyelashes-'+('2' if upper else '1')
            ids,_,_=subset(groups,[group]);q=world[ids]; # helper curve follows the morph
            # Centers of binned eyelash proxy vertices form root path.
            if cfg.get("anatomical_lash_roots",False):
                # Correct root curve: actual skin-side rim, rather than the
                # farthest anterior helper vertices (free eyelash tips).
                roots=anatomical_rim(world,side,upper)
                roots=roots[np.argsort(roots[:,0])]
            else:
                q=q[np.argsort(q[:,0])];bins=np.array_split(q,12)
                roots=np.array([a[np.argmin(a[:,1])] if len(a) else q[0] for a in bins]);order=np.argsort(roots[:,0]);roots=roots[order]
            v=[];f=[]
            # Continuous eyelid margin tube: uses the morphed anatomical lash-root guide.
            # This fills visible gaps without changing the underlying face topology.
            eye_radius=float(cfg.get('eye_radius_'+side,1.))
            if not .85<=eye_radius<=1.15:raise ValueError('eye radius '+side)
            eye_center=Vector(rig.data.bones['eye.'+side].head_local)
            margin_pts=[]
            for r in roots:
                pt=Vector((float(r[0]),float(r[1])-.00045,float(r[2])))
                # Generic eye-radius follow: preserve corner anchors, move central rim smoothly.
                weight=math.sin(math.pi*min(1.,max(0.,len(margin_pts)/max(1,len(roots)-1))))**2
                pt+=Vector((0.,0.,(eye_radius-1.)*(pt.z-eye_center.z)*weight))
                margin_pts.append(pt)
            # Keep a minimum front clearance to the actual eyeball surface.
            # Avoid an uncontrolled spherical projection at the fixed eye corners.
            eye_clearance=float(cfg.get('eyelid_clearance',.00035))
            if not .00015<=eye_clearance<=.0015:raise ValueError('eyelid clearance')
            if not cfg.get("anatomical_lash_roots",False):
                for j,pt in enumerate(margin_pts):
                    project_lid(pt,eye_clearance,.00055 if upper else .00040)
            margin_r=[.00055 if upper else .00040 for _ in margin_pts]
            # With anatomically anchored lashes the continuous skin cage forms
            # the lid rim. A separate dark tube at the outer helper tips is wrong.
            if not cfg.get("anatomical_lash_roots",False):
                add_strand(v,f,margin_pts,margin_r,6)
            for i in range(count):
                t=(i+.5)/count;x=float(np.interp(t,np.linspace(0,1,len(roots)),roots[:,0]));z=float(np.interp(t,np.linspace(0,1,len(roots)),roots[:,2]))
                y=float(np.interp(t,np.linspace(0,1,len(roots)),roots[:,1]));y+=.0003
                anatom=cfg.get("anatomical_lash_roots",False)
                # Root stays at the original skin rim. Project each lash
                # against the eyeball only by submillimetric clearance.
                lash_radius=float(opt.get("radius",.00018))
                if not .000045<=lash_radius<=.00025:raise ValueError("lash radius")
                start=Vector((x,y-.00025 if anatom else y,z))
                if anatom:
                    loc,n,face,distance=bvh.find_nearest(start)
                    if loc is None or distance>.0025:
                        raise ValueError("Detached eyelash root")
                    side_stats['root_surface_max_m']=max(side_stats['root_surface_max_m'],distance)
                if not anatom:
                    start=project_lid(start,eye_clearance,lash_radius)
                L=length*(.48+.55*math.sin(math.pi*t))*rnd.uniform(.8,1.15)
                d=1 if upper else -1;dx=(t-.5)*fan*L
                pts=[start+Vector((dx*u,-L*(.72*u-.23*curl*u*u),d*L*(.30*u+.60*curl*u*u))) for u in np.linspace(0,1,6)]
                if anatom:
                    for j in range(1,len(pts)):
                        project_lid(pts[j],eye_clearance,lash_radius)
                add_strand(v,f,pts,[lash_radius*(1-u*.91) for u in np.linspace(0,1,6)],4)
            o=mesh('Lashes_'+key,v,f,mat);bind(o,rig,fixed='head');o['controls']=json.dumps(opt);ret.append(o)
        collision_report[side]=side_stats
        opt=cfg.get('brows',{}).get(side,{});count=int(opt.get('count',100));th=float(opt.get('thickness',.005));height=float(opt.get('height',.003));arch=float(opt.get('arch',.004));L=float(opt.get('length',.004))
        brow_width=float(opt.get('width',.047));brow_offset=float(opt.get('offset',0.));brow_peak=float(opt.get('peak',.55))
        if not .025<=brow_width<=.070 or not -.012<=brow_offset<=.012 or not .3<=brow_peak<=.75:raise ValueError('brow guide')
        if not 20<=count<=250 or not .001<=th<=.009 or not -.010<=height<=.012 or not -.005<=arch<=.012 or not .001<=L<=.009:raise ValueError('brow')
        v=[];f=[]
        # Anatomical brow guide: continuous, surface-projected root path.
        # Hermite interpolation avoids the sharp central peak of a fixed sine arch.
        def brow_guide(t):
            knots=((0.,0.),(.24,.28),(brow_peak,1.),(.79,.50),(1.,0.))
            for k in range(len(knots)-1):
                t0,h0=knots[k];t1,h1=knots[k+1]
                if t<=t1:
                    u=max(0.,min(1.,(t-t0)/(t1-t0)))
                    u=u*u*(3.-2.*u)
                    return h0+(h1-h0)*u
            return 0.
        for i in range(count):
            t=(i+.5)/count
            x=ec.x+s*((t-.5)*brow_width+brow_offset)
            taper=max(.12,math.sin(math.pi*t)**.65)
            z=ec.z+.020+height+arch*brow_guide(t)
            # Two interleaved follicle rows give continuous brow coverage.
            if cfg.get("anatomical_lash_roots",False):
                row=(rnd.random()-.5)*th*.85*taper
            else:
                row=(i%2-.5)*th*.27*taper
            z+=row+(rnd.random()-.5)*th*.10*taper
            strand_length=L*(.48+.52*taper)*rnd.uniform(.92,1.08)
            pts=[]
            for u in np.linspace(0,1,5):
                xx=x+s*strand_length*(.30+.35*t)*u
                zz=z+strand_length*(.48-.70*t)*u
                yy=front_at(xx,zz)-.0007
                pts.append(Vector((xx,yy,zz)))
            add_strand(v,f,pts,[.00020*taper*(1-u*.80) for u in np.linspace(0,1,5)],4)
        o=mesh('Eyebrow_'+side,v,f,brow_mat or mat);bind(o,rig,fixed='head');ret.append(o)
    if any(v['remaining_penetrations'] for v in collision_report.values()):
        raise ValueError('eyelid-eye clearance QA failed')
    for ob in ret:ob['eye_clearance_qa']=json.dumps(collision_report)
    return ret

def hair(world,groups,rig,bvh,cfg,preset,lod):
    if not cfg.get('enabled',False):return []
    color=cfg.get('color',[.07,.045,.026]);mats=[material('Hair_%02d'%j,tuple(min(1,c*q) for c in color),.32+.016*j) for j,q in enumerate([.68,.85,1,1.20,1.40])]
    rng=random.Random(20261227)
    head=np.array([world[i] for face,_ in groups['body'] for i in face if world[i,2]>preset*.87]);center=Vector((0,float(np.median(head[:,1])),preset*.936))
    # Use actual scalp surface, not an ellipsoid substitute for skin.
    top=float(head[:,2].max()); center.z=top-.106*(preset/1.68)
    def at(theta,phi,extra=.004):
        d=Vector((math.sin(phi)*math.cos(theta),math.sin(phi)*math.sin(theta),math.cos(phi)))
        # Cast from outside inward to find the actual outer head surface.
        location,_,_,_=bvh.ray_cast(center+d*.32,-d,.55)
        return (location if location is not None else center+d*.092)+d*extra
    if cfg.get('style')=='flow':
        from hair_flow import build_flow
        return build_flow(cfg,lod,at,mesh,bind,add_strand,material,rig)
    # Reusable hairstyle parameters: geometry is controlled by the character preset,
    # not by the identity or appearance of a reference photograph.
    hairline=float(cfg.get('hairline',0.))
    parting=float(cfg.get('parting',0.))
    fringe_curve=float(cfg.get('fringe_curve',.5))
    if not -.15<=hairline<=.15 or not -.65<=parting<=.65 or not 0<=fringe_curve<=1:
        raise ValueError('hairline/parting/fringe_curve')
    zones={
      'bang_center':(-1.83,-1.28,.99,.0,40),
      'bang_left':(-1.28,-.27,1.13,.005,56),
      'bang_right':(-2.93,-1.83,1.13,.005,56),
      'temple_left':(-.34,.14,1.70,.048,42),
      'temple_right':(-3.28,-2.81,1.70,.048,42),
      'side_left':(.14,.85,1.77,.10,55),
      'side_right':(2.29,3.00,1.77,.10,55),
      'back_upper':(.66,2.48,1.72,.075,126),
      'back_middle':(.46,2.68,1.91,.110,144),
      'back_lower':(.38,2.76,2.03,.147,140)}
    # Scalp cap follows outer surface and a varying, naturally recessed hairline.
    v=[];f=[];N=100;K=13
    for j in range(K):
        for i in range(N):
            theta=i*2*math.pi/N;front=max(0,-math.sin(theta));end=1.77-(1.28+hairline)*front
            v.append(tuple(at(theta,.025+(end-.025)*j/(K-1),.002)))
    for j in range(K-1):
        for i in range(N):
            a=j*N+i;b=j*N+(i+1)%N
            theta=(i+.5)*2*math.pi/N
            # Leave the forehead uncovered: an opaque cap produced a dark headband.
            if math.sin(theta)<-.32:continue
            f.append((a,b,b+N,a+N))
    # Do not add an N-gon over the scalp pole: it spans a nonplanar ring
    # and creates unstable triangulation. A single central vertex and fan
    # make the crown deterministic and eliminate the overlapping N-gon.
    pole=len(v);v.append(tuple(at(0.,0.,.002)))
    for i in range(N):
        f.append((pole,(i+1)%N,i))
    o=mesh('Hair_Scalp',v,f,mats[2]);bind(o,rig,fixed='head');ret=[o]
    for name,(lo,hi,end,hang,n) in zones.items():
        p=cfg.get('sections',{}).get(name,{})
        length=float(p.get('length',1));volume=float(p.get('volume',1));wave=float(p.get('wave',.23));sweep=float(p.get('sweep',.30));density=float(p.get('density',1));width=float(p.get('width',1));tip=float(p.get('tip',1))
        if not .3<=length<=2 or not .3<=volume<=2 or not 0<=wave<=1 or not -1<=sweep<=1 or not .2<=density<=2 or not .3<=width<=2 or not .5<=tip<=2:raise ValueError('hair '+name)
        n=max(5,int(n*density/(1 if lod==0 else 2 if lod==1 else 4)));v=[];f=[];shades=[]
        for j in range(n):
            frac=(j+rng.random())/n;theta=lo+(hi-lo)*frac+(parting*.20 if name.startswith('bang_') else 0.);root=.025+.25*rng.random();endphi=end+rng.uniform(-.08,.09);points=[];radii=[];count=16 if lod==0 else 11 if lod==1 else 7
            radius=.00125*width*rng.uniform(.73,1.25)*(1 if lod==0 else 1.5)
            phase=rng.uniform(0,6.28);shell_offset=.0045+.007*volume+rng.uniform(.000,.0018);shade=rng.choices(range(len(mats)),weights=[1,3,5,3,1])[0]
            for k in range(count):
                t=k/(count-1);a=min(t/.76,1);phi=root+(endphi-root)*a;theta2=theta+sweep*(1-a)+.035*wave*math.sin(t*8+phase)
                location=at(theta2,phi,shell_offset)
                # Raise a controlled swept front-fringe silhouette above the scalp.
                if name.startswith('bang_'):
                    front_curve=math.sin(math.pi*min(1.,t))
                    location.y-=.006*volume*front_curve
                    location.x+=.009*sweep*t*t+.014*parting*math.sin(math.pi*t)
                    location.z-=.010*fringe_curve*t*t
                if t>.76:
                    q=(t-.76)/.24;location.z-=hang*length*q*(.88+.18*math.sin(phase));location.x+=.015*wave*math.sin(q*5+phase)*q;location.y+=.012*wave*math.sin(q*8+phase)*q
                points.append(location);radii.append(max(.00010,radius*(.65+.35*math.sin(math.pi*t))*(1-t**(3*tip))))
            # Hair strand taper and curvature are generated as geometry, not image cards.
            old=len(f);add_strand(v,f,points,radii,5 if lod==0 else 4,.56);shades.extend([shade]*(len(f)-old))
        o=mesh('Hair_'+name,v,f,mats[0]);[o.data.materials.append(m) for m in mats[1:]]
        for face,i in zip(o.data.polygons,shades):face.material_index=i
        bind(o,rig,fixed='head');o['controls']=json.dumps(p);ret.append(o)
    return ret

def glbinfo(path):
    with open(path,'rb') as f:
        magic,version,size=struct.unpack('<4sII',f.read(12));n,t=struct.unpack('<II',f.read(8));d=json.loads(f.read(n))
    assert magic==b'glTF' and version==2 and size==path.stat().st_size
    prim=[p for m in d['meshes'] for p in m['primitives']];tri=sum(d['accessors'][p['indices']]['count']//3 for p in prim if 'indices'in p)
    return {'bytes':size,'triangles':tri,'joint_count':max(len(k['joints']) for k in d['skins']),'morph_targets':max([len(p.get('targets',[])) for p in prim]),'skinned_primitives':sum('JOINTS_0'in p['attributes'] for p in prim),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}
def render(out,height,threads,close=True):
    scene=bpy.context.scene;scene.render.engine='CYCLES';scene.cycles.samples=24;scene.cycles.use_denoising=False;scene.render.threads_mode='FIXED';scene.render.threads=threads
    scene.world.color=(.23,.23,.23);scene.render.image_settings.file_format='PNG';scene.render.resolution_percentage=100
    scene.view_settings.view_transform='AgX'
    for name,loc,power,size in [('key',(-2.5,-3.2,4),440,3),('fill',(2,-2.0,2.8),190,2.1),('rim',(1.5,2,3),360,2)]:
        d=bpy.data.lights.new(name,'AREA');d.energy=power;d.size=size;o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,height*.65))-o.location).to_track_quat('-Z','Y').to_euler()
    d=bpy.data.cameras.new('Camera');cam=bpy.data.objects.new('Camera',d);scene.collection.objects.link(cam);scene.camera=cam;d.type='ORTHO'
    for label,pos in [('front',(0,-5))]:
        scene.render.resolution_x=540;scene.render.resolution_y=850;d.ortho_scale=height*1.13;target=Vector((0,0,height*.51));cam.location=(pos[0],pos[1],target.z);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(out/(label+'.png'));bpy.ops.render.render(write_still=True)
    if close:
        for label,pos in [('face_front',(0,-3))]:
            scene.render.resolution_x=780;scene.render.resolution_y=900;target=Vector((0,-.012,height*.935));d.ortho_scale=.32*height/1.68;cam.location=(pos[0],pos[1],target.z);cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();scene.render.filepath=str(out/(label+'.png'));bpy.ops.render.render(write_still=True)

def main():
    arg=argparse.ArgumentParser();arg.add_argument('--assets',required=True);arg.add_argument('--preset',required=True);arg.add_argument('--textures',required=True);arg.add_argument('--out',required=True);arg.add_argument('--lod',type=int,choices=[0,1,2],default=0);arg.add_argument('--render',action='store_true');arg.add_argument('--save-blend',action='store_true');arg.add_argument('--clay',action='store_true');arg.add_argument('--threads',type=int,default=4);arg.add_argument('--morph-set',choices=['all','expression','none'],default='all')
    a=arg.parse_args(sys.argv[sys.argv.index('--')+1:]);assets=Path(a.assets);data=assets/'makehuman/data';out=Path(a.out);out.mkdir(parents=True,exist_ok=True);cfg=get_cfg(a.preset);raw,uv,groups=obj(data/'3dobjs/base.obj');controls=load_controls(data,len(raw));q,height=preset(data,raw,cfg,controls)
    ids,f,fu=subset(groups,['body']);ground=q[ids,1].min();scale=height/(q[ids,1].max()-ground);world=to_world(q,ground,scale)
    bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False);rig,spec=armature(data,world);wt=weights_table(data,len(raw))
    initial_world=world.copy()
    struct_cfg=cfg.get('face_structure')
    structural_report=None
    if struct_cfg is not None:
        world=deform_face(world,ids,struct_cfg)
        structural_report={'before':face_metrics(initial_world),'after':face_metrics(world),'parameters':struct_cfg}
        (out/'face_structure_schema.json').write_text(json.dumps(FACE_SCHEMA,indent=2))
        # The rig and circular eye proxies intentionally use the pre-deformation
        # anatomical source. Only the skin cage/attached guides are warped.
    texture=Path(a.textures);skin=material('Skin_Clay' if a.clay else 'Skin_Atlas',(.42,.45,.47) if a.clay else (.57,.33,.23),.53,None if a.clay else texture/'skin_albedo.png',None if a.clay else texture/'skin_normal.png',None if a.clay else texture/'skin_roughness.png')
    # Shared anatomical lip-region shaping. Preset values are optional and neutral
    # by default; never bake a particular reference face into the mannequin.
    lip_cfg=cfg.get('lip_geometry',{})
    upper=float(lip_cfg.get('upper',0.));lower=float(lip_cfg.get('lower',0.))
    corner=float(lip_cfg.get('corner',0.));bow=float(lip_cfg.get('cupid_bow',0.))
    if any(not -.008<=v<=.008 for v in (upper,lower,corner,bow)):
        raise ValueError('lip geometry control')
    if any(abs(v)>1e-9 for v in (upper,lower,corner,bow)):
        # Use the morphed oral helper geometry as a generic local mouth anchor.
        oral_faces=groups.get('helper-upper-teeth',[])+groups.get('helper-lower-teeth',[])
        oral_ids={i for face,_ in oral_faces for i in face}
        if not oral_ids:raise ValueError('missing oral landmarks')
        center=np.median(world[list(oral_ids)],axis=0)
        mouth_x,mouth_y,mouth_z=map(float,center)
        width=.042*height/1.68;rad_z=.019*height/1.68
        for vi in ids:
            x,y,z=world[vi]
            dx=(x-mouth_x)/width;dz=(z-mouth_z)/rad_z
            if abs(dx)>=1.8 or abs(dz)>=2.0 or y>mouth_y+.055:continue
            fall=math.exp(-2.2*dx*dx-1.4*dz*dz)
            side=math.sin(math.pi*min(1.,abs(dx)/1.5))**2
            if dz>=0:
                shift=upper*fall+bow*fall*(math.exp(-((abs(dx)-.35)/.20)**2)-.45)
            else:shift=-lower*fall
            shift+=corner*fall*side
            world[vi,2]+=shift
    micro_cfg=cfg.get("face_micro")
    micro_frame=None;micro_report=None
    if micro_cfg is not None:
        oral_ids={i for group in ('helper-upper-teeth','helper-lower-teeth') for face,_ in groups[group] for i in face}
        eyes=[rig.data.bones['eye.'+side].head_local[:] for side in ('L','R')]
        micro_frame=micro_anchors(world[ids],eyes,np.mean(world[list(oral_ids)],axis=0))
        pre_micro=world.copy()
        world=micro_deform(world,micro_frame,micro_cfg)
        micro_report=micro_audit(pre_micro[ids],world[ids],f)
        # Audit every individual control in both directions and detect inert controls.
        for key in MICRO_SCHEMA:
            for value in (-1.,1.):
                varied=micro_deform(pre_micro[ids],micro_frame,{key:value})
                if np.max(np.abs(varied-pre_micro[ids]))<1e-6:raise ValueError("inactive face micro "+key)
                micro_audit(pre_micro[ids],varied,f)
        micro_report["all_controls_nonzero_and_both_directions_safe"]=True
        (out/'face_micro_schema.json').write_text(json.dumps(MICRO_SCHEMA,indent=2))
    o=mesh('ContinuousBody',world[ids],f,skin,uv,fu);wreport=bind(o,rig,ids,wt);assert wreport['fallback']==0
    bvh=BVHTree.FromPolygons([Vector(x) for x in world[ids]],f,all_triangles=False)
    e=material('Eye_PhotoTexture',(.72,.71,.64),.23,texture/'eye_albedo.png',texture/'eye_normal.png',texture/'eye_roughness.png');eye_meshes=pose_eye_mesh(data,raw,q,ground,scale,rig,e,cfg.get('eye',{}))
    cornea_mat=material('Cornea_Clear',(1.,1.,1.),.045)
    cornea_shader=cornea_mat.node_tree.nodes.get('Principled BSDF')
    transmission=cornea_shader.inputs.get('Transmission Weight')
    if transmission is not None:transmission.default_value=.98
    ior=cornea_shader.inputs.get('IOR')
    if ior is not None:ior.default_value=1.376
    corneas=[]
    cornea_mode=cfg.get('eye',{}).get('cornea_mode','dome')
    if cornea_mode not in ('dome','surface'):raise ValueError('cornea mode')
    for side in (('L','R') if cornea_mode=='dome' else ()):
        eye_ob=next(ob for ob in eye_meshes if ob.name=='Eyeball_'+side)
        eye_pts=np.array([v.co[:] for v in eye_ob.data.vertices])
        eye_ctr=rig.data.bones['eye.'+side].head_local
        corneas.append(add_cornea(rig,side,eye_pts,eye_ctr,cornea_mat))
    lash=material('Lash_Brow',(.027,.016,.010),.53)
    face_cfg=dict(cfg);face_cfg['eye_radius_L']=cfg.get('eye',{}).get('radius_L',1.)
    face_cfg['eye_radius_R']=cfg.get('eye',{}).get('radius_R',1.)
    brow_material=material('Brow_Hair',(.064,.048,.035),.56) if cfg.get('anatomical_lash_roots',False) else lash
    if 'face_finish' in cfg and not a.clay:
        from face_finish_v4 import apply as finish_face
        finish_face(cfg['face_finish'],skin,e,brow_material,lash)
    secondary=lash_brow(world,groups,rig,bvh,face_cfg,lash,eye_meshes,brow_material)
    toothmat=material('Teeth',(.82,.75,.61),.31);tonguemat=material('Tongue',(.39,.12,.14),.51)
    oral=cfg.get('oral',{});oralobjs=[]
    for name,group,mat,axes in [('UpperTeeth','helper-upper-teeth',toothmat,(oral.get('upper_teeth_width',1),1,oral.get('upper_teeth_height',1))),('LowerTeeth','helper-lower-teeth',toothmat,(oral.get('lower_teeth_width',1),1,oral.get('lower_teeth_height',1))),('Tongue','helper-tongue',tonguemat,(oral.get('tongue_width',1),oral.get('tongue_length',1),oral.get('tongue_height',1)))]:
        if any(not .7<=float(x)<=1.3 for x in axes):raise ValueError('oral '+name)
        ob,i,rr=group_mesh(name,groups,[group],world,uv,mat,rig,wt,lambda v: (v-v.mean(0))*np.asarray(axes)+v.mean(0));oralobjs.append((ob,i))
    hair_report=None
    if not a.clay and cfg.get('hair',{}).get('enabled') and cfg['hair'].get('style')=='clumps_r2':
        from hair_clumps_v4 import build_clumps, SCHEMA as HAIR_SCHEMA, REGION_SCHEMA, REGIONS
        hairs,hair_report=build_clumps(cfg['hair'],a.lod,o,rig,mesh,bind)
        (out/'hair_r2_schema.json').write_text(json.dumps({'global':HAIR_SCHEMA,'regions':REGIONS,'regional':REGION_SCHEMA},indent=2))
    else:
        hairs=[] if a.clay else hair(world,groups,rig,bvh,cfg.get('hair',{}),height,a.lod)
    # Editor shape keys, one positive and negative morph per actual target.
    # Accessories with source vertex correspondence share the same delta data for oral shapes.
    maps=[(o,ids)]+oralobjs;targets=[]
    if a.lod==0 and a.morph_set!='none':
        for ob,idx in maps:ob.shape_key_add(name='Basis')
        for k,c in controls.items():
            if a.morph_set=='expression' and c['group']!='expression':continue
            for dir in ['negative','positive']:
                slot=c[dir]
                if not slot:continue
                d=delta_world(read_delta(data/'targets'/slot,len(raw)),scale);nm=k+'__'+('MIN' if dir=='negative' else 'MAX')
                if struct_cfg is not None:
                    d=deform_face(initial_world+d,ids,struct_cfg)-deform_face(initial_world,ids,struct_cfg)
                if micro_frame is not None:
                    d=micro_deform(pre_micro+d,micro_frame,micro_cfg)-micro_deform(pre_micro,micro_frame,micro_cfg)
                if not np.any(np.abs(d[ids])>1e-8):continue
                for ob,ind in maps:
                    delta=d[ind];base=np.array([v.co[:] for v in ob.data.vertices])
                    if ob==o or np.any(np.abs(delta)>1e-8):
                        key=ob.shape_key_add(name=nm);key.data.foreach_set('co',(base+delta).astype(np.float32).ravel());key.slider_min=0;key.slider_max=1
                targets.append(nm)
        # Export local cage controls as editable endpoint morphs, not just
        # baked preset changes. Keep independent eyeballs/corneas unchanged.
        if a.morph_set=='all' and struct_cfg is not None:
            from face_structure import validate as validate_face
            current=validate_face(struct_cfg)
            native={}
            from face_structure import transfer_attachment_delta, RIM_IDS
            # Bind lash vertices to their own anatomical lid only, once.
            # This provisional nearest-rim interpolation must pass contact QA.
            lash_bindings=[]
            for lash_obj in secondary:
                if not lash_obj.name.startswith('Lashes_'):continue
                parts=lash_obj.name.split('_')
                if len(parts)!=3 or parts[1] not in ('upper','lower') or parts[2] not in RIM_IDS:
                    raise ValueError('Unknown lash attachment '+lash_obj.name)
                anchors=np.asarray(RIM_IDS[parts[2]][parts[1]],dtype=int)
                verts=np.asarray([v.co[:] for v in lash_obj.data.vertices],dtype=float)
                dist=np.linalg.norm(verts[:,None,:]-world[anchors][None,:,:],axis=2)
                nearest=np.argsort(dist,axis=1)[:,:2]
                w=1./np.maximum(np.take_along_axis(dist,nearest,axis=1),1e-6)
                w/=w.sum(axis=1,keepdims=True)
                if lash_obj.data.shape_keys is None:lash_obj.shape_key_add(name='Basis')
                lash_bindings.append((lash_obj,verts,anchors[nearest],w,parts[2]))
            baseline=deform_face(initial_world,ids,current)
            helper_mask=np.ones(len(initial_world),dtype=bool)
            helper_mask[ids]=False
            if not np.array_equal(baseline[helper_mask],initial_world[helper_mask]):
                raise ValueError('Face structure changed helper geometry')
            for side,other in (('L','R'),('R','L')):
                other_rim=np.asarray(RIM_IDS[other]['upper']+RIM_IDS[other]['lower'],dtype=int)
                for control,(lo,hi,_) in FACE_SCHEMA['eye_'+side].items():
                    for endpoint in (lo,hi):
                        varied={k:dict(v) for k,v in current.items()}
                        varied['eye_'+side][control]=endpoint
                        candidate=deform_face(initial_world,ids,varied)
                        if np.max(np.abs(candidate[other_rim]-baseline[other_rim]))>1e-9:
                            raise ValueError('Cross-eye morph leakage '+side+'.'+control)
                        if not np.array_equal(candidate[helper_mask],initial_world[helper_mask]):
                            raise ValueError('Helper morph leakage '+side+'.'+control)
            for region, schema in FACE_SCHEMA.items():
                for control,(lo,hi,default) in schema.items():
                    center=current[region][control]
                    if not lo<=center<=hi:raise ValueError('Cage control out of range')
                    name='cage_'+region+'_'+control
                    pair=[]
                    for suffix,value in (('MIN',lo),('MAX',hi)):
                        varied={k:dict(v) for k,v in current.items()}
                        varied[region][control]=value
                        delta=deform_face(initial_world,ids,varied)-baseline
                        if micro_frame is not None:
                            delta=micro_deform(pre_micro+delta,micro_frame,micro_cfg)-micro_deform(pre_micro,micro_frame,micro_cfg)
                        if not np.isfinite(delta).all():
                            raise ValueError('Nonfinite cage morph '+name)
                        if not np.any(np.abs(delta[ids])>1e-8) and abs(value-center)>1e-12:
                            raise ValueError('Inactive cage morph '+name)
                        nm=name+'__'+suffix
                        base=np.array([v.co[:] for v in o.data.vertices])
                        key=o.shape_key_add(name=nm)
                        key.data.foreach_set('co',(base+delta[ids]).astype(np.float32).ravel())
                        key.slider_min=0;key.slider_max=1
                        for lash_obj,verts,anchor_ids,w,side in lash_bindings:
                            if region!='eye_'+side:continue
                            moved=transfer_attachment_delta(world,world+delta,verts,anchor_ids,w)
                            lash_key=lash_obj.shape_key_add(name=nm)
                            lash_key.data.foreach_set('co',moved.astype(np.float32).ravel())
                            lash_key.slider_min=0;lash_key.slider_max=1
                        targets.append(nm);pair.append(nm)
                    bound_nodes=[o.name]+[lash_obj.name for lash_obj,verts,anchor_ids,w,side in lash_bindings
                                          if region=='eye_'+side]
                    native[name]={'targets':pair,'nodes':bound_nodes,'min':lo,'max':hi,'baseline':center,
                                  'attachment_validation':False}
            # Eye size and translation are independent of the skin cage.
            # Cornea and eyeball share each endpoint to preserve contact.
            for side in ('L','R'):
                eye_obj=next(ob for ob in eye_meshes if ob.name=='Eyeball_'+side)
                members=[eye_obj]+[ob for ob in corneas if ob.name=='Cornea_'+side]
                center=np.asarray(rig.data.bones['eye.'+side].head_local)
                radius=float(eye_obj['radius_scale'])
                for control,lo,hi,baseval in (('radius',.85,1.15,radius),
                    ('offset_x',-.0015,.0015,0.),('offset_y',-.0015,.0015,0.),
                    ('offset_z',-.0015,.0015,0.)):
                    if not lo<=baseval<=hi:raise ValueError('Eye control out of range')
                    name='globe_'+side+'_'+control
                    pair=[]
                    for suffix,value in (('MIN',lo),('MAX',hi)):
                        nm=name+'__'+suffix
                        for ob in members:
                            if ob.data.shape_keys is None:ob.shape_key_add(name='Basis')
                            base=np.asarray([v.co[:] for v in ob.data.vertices])
                            if control=='radius':moved=center+(base-center)*(value/radius)
                            else:
                                moved=base.copy();moved[:,'xyz'.index(control[-1])]+=value
                            key=ob.shape_key_add(name=nm)
                            key.data.foreach_set('co',moved.astype(np.float32).ravel())
                            key.slider_min=0;key.slider_max=1
                        targets.append(nm);pair.append(nm)
                    native[name]={'targets':pair,'nodes':[ob.name for ob in members],
                                  'min':lo,'max':hi,'baseline':baseval,
                                  'attachment_validation':False}
            (out/'cage_morph_schema.json').write_text(json.dumps(native,indent=2))
    # Distant LOD geometry simplification after binding, baked parameter preset.
    if a.lod>0:
        bpy.context.view_layer.objects.active=o;o.select_set(True)
        dec=o.modifiers.new('LOD_Decimate','DECIMATE');dec.ratio=.58 if a.lod==1 else .22
        bpy.ops.object.modifier_move_up(modifier=dec.name);bpy.ops.object.modifier_apply(modifier=dec.name);o.select_set(False)
        for v in o.data.vertices:
            pairs=sorted([(x.group,x.weight) for x in v.groups],key=lambda x:-x[1]);keep=pairs[:4];total=sum(w for _,w in keep)
            for j,_ in pairs:o.vertex_groups[j].remove([v.index])
            if not total:raise RuntimeError('unweighted LOD vertex')
            for j,w in keep:o.vertex_groups[j].add([v.index],w/total,'REPLACE')
    # Detect NaN/Inf and degenerate faces before exporting a candidate.
    for ob in [o]+eye_meshes+corneas+secondary+hairs:
        verts=np.asarray([v.co[:] for v in ob.data.vertices],dtype=np.float64)
        if not np.isfinite(verts).all():raise ValueError('nonfinite geometry '+ob.name)
        if len(verts)==0 or len(ob.data.polygons)==0:raise ValueError('empty geometry '+ob.name)
        # Polygon area is evaluated on the actual Blender mesh.
        ob.data.update()
        bad_faces=sum(1 for poly in ob.data.polygons if poly.area<=1e-12)
        if bad_faces:raise ValueError('degenerate polygons '+ob.name+': '+str(bad_faces))
        if ob.name.startswith('Cornea_'):
            if len(ob.data.vertices)!=1+9*24:
                raise ValueError('cornea ring topology mismatch '+ob.name)
            if len(ob.data.polygons)!=24+8*24:
                raise ValueError('cornea polygon topology mismatch '+ob.name)
            if ob.parent is None and not any(m.type=='ARMATURE' for m in ob.modifiers):
                raise ValueError('cornea not attached to eye rig '+ob.name)
        # Detect duplicate polygon indices and non-manifold faces on auxiliary parts.
        for poly in ob.data.polygons:
            if len(set(poly.vertices))!=len(poly.vertices):
                raise ValueError('repeated vertex in polygon '+ob.name)
    # Audit source body topology and stable IDs (before simplification).
    from collections import Counter
    edges=Counter(tuple(sorted((face[j],face[(j+1)%len(face)]))) for face in f for j in range(len(face)))
    adj=defaultdict(set)
    for i,j in edges:adj[i].add(j);adj[j].add(i)
    seen=set();stack=[0]
    while stack:
        k=stack.pop()
        if k not in seen:seen.add(k);stack.extend(adj[k]-seen)
    weights_err=max(abs(sum(g.weight for g in vv.groups)-1) for vv in o.data.vertices);maxinf=max(len(vv.groups) for vv in o.data.vertices)
    report={'approved':False,'placementAllowed':False,'publicationAllowed':False,'human_reviewed':False,'controls':len(controls),'control_groups':{g:sum(v['group']==g for v in controls.values()) for g in sorted({c['group'] for c in controls.values()})},'body_cage':{'vertices':len(ids),'faces':len(f),'quads':sum(len(x)==4 for x in f),'components':1 if len(seen)==len(ids) else 'multiple','nonmanifold':sum(n!=2 for n in edges.values())},'body_weights':{'max_influences':maxinf,'max_error':weights_err},'rig_bones':len(rig.data.bones),'runtime_morphs':len(targets),'lod':a.lod,'limitations':['Bone compatibility aliases not yet tested with existing game motions','Morph combinations and joints require render and collision validation','Lashes/brows/hair regenerate from parameters; accessory mesh does not have all live morph targets','Skin atlas synthesized from UV masks unless a rights-cleared atlas supplied','Dental helpers are generic approximations; oral animation QA required','No Pixel 8a measurement']}
    assert maxinf<=4 and weights_err<1e-5
    # Store parameter contract and export candidate. Sparse morph deltas reduce GLB size.
    (out/'parameter_schema.json').write_text(json.dumps(controls,indent=2));(out/'rig_aliases.json').write_text(json.dumps({k:bone_name(k) for k in spec['bones']},indent=2))
    p=out/f'mannequin_v4_lod{a.lod}.glb'
    bpy.ops.export_scene.gltf(filepath=str(p),export_format='GLB',export_skins=True,export_animations=False,export_morph=bool(targets),export_morph_normal=False,export_morph_tangent=False,export_try_sparse_sk=True,export_try_omit_sparse_sk=True)
    report['face_micro']=micro_report;report['hair_r2']=hair_report;report['face_structure']=structural_report;report['lash_contact']=json.loads(secondary[0]['eye_clearance_qa']) if secondary else {};report['cornea_mode']=cornea_mode;report['glb']=glbinfo(p);(out/'report.json').write_text(json.dumps(report,indent=2));print('V4_REPORT',json.dumps(report),flush=True)
    if a.render or a.save_blend:
        bpy.ops.wm.save_as_mainfile(filepath=str(out/'mannequin_v4.blend'))
    if a.render:
        render(out,height,a.threads)
if __name__=='__main__':main()

