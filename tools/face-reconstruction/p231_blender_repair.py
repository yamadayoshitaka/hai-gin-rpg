"""P231 candidate only. Exact P230 input; no replacement generic head."""
import bpy, sys, json, math, numpy as np
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree

root, output, repo = map(lambda s:Path(s).resolve(),sys.argv[sys.argv.index("--")+1:])
output.mkdir(parents=True,exist_ok=True)
POSES=['joy','anger','sad','fun','A','I','U','E','O','blink']
CAST={'commander-female':('female',None),'commander-male':('male',5),'iris':('female',3),'lucia':('female',4)}
SKIN={'head_skin','upper_lid_L','lower_lid_L','upper_lid_R','lower_lid_R','nose','neck','upper_lip','lower_lip','ear_L','ear_R'}
def world(o,coords):
    return np.asarray([tuple(o.matrix_world @ Vector(c)) for c in coords],dtype=np.float64)
def smooth(t):
    t=np.clip(t,0,1);return t*t*(3-2*t)
def rgba(o):
    attr=o.data.color_attributes.active_color or next(iter(o.data.color_attributes),None)
    if attr is None: raise RuntimeError('Missing projected source color '+o.name)
    c=np.asarray([tuple(a.color) for a in attr.data])
    if attr.domain=='POINT':return c
    ids=np.asarray([l.vertex_index for l in o.data.loops]);s=np.zeros((len(o.data.vertices),4));np.add.at(s,ids,c)
    return s/np.maximum(1,np.bincount(ids,minlength=len(s)))[:,None]
def coords(o,key=None):
    d=o.data.vertices if key is None else o.data.shape_keys.key_blocks[key].data
    return world(o,[v.co for v in d])
def make_skin(parts):
    vs=[];fs=[];cs=[];ds={k:[] for k in POSES};groups={};n=0
    for o in parts:
        v=coords(o);vs.append(v);cs.append(rgba(o))
        o.data.calc_loop_triangles()
        fs.extend([tuple(n+i for i in p.vertices) for p in o.data.loop_triangles])
        groups[o.name]=np.arange(n,n+len(v));n+=len(v)
        for k in POSES:ds[k].append(coords(o,k)-v)
    v=np.concatenate(vs);c=np.concatenate(cs)
    _,ix=np.unique(np.round(v/1e-6).astype(np.int64),axis=0,return_inverse=True)
    count=np.bincount(ix);nv=len(count)
    def merge(a):
        b=np.zeros((nv,a.shape[1]));np.add.at(b,ix,a);return b/count[:,None]
    v=merge(v);c=merge(c);d={k:merge(np.concatenate(ds[k])) for k in POSES}
    f=ix[np.asarray(fs)];f=f[(f[:,0]!=f[:,1])&(f[:,1]!=f[:,2])&(f[:,2]!=f[:,0])]
    _,keep=np.unique(np.sort(f,axis=1),axis=0,return_index=True);f=f[np.sort(keep)]
    # Shared vertices across former regions remove artificial patch seams.
    # Work only in side cheek and neck. Lip/eyelid aperture rims stay protected.
    mouth=v[ix[groups['upper_lip']]].mean(0)
    eye=(v[ix[groups['upper_lid_L']]].mean(0)+v[ix[groups['upper_lid_R']]].mean(0))/2
    width=np.ptp(v[:,0]); height=np.ptp(v[:,2])
    e=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    i,j=e.T;deg=np.bincount(np.r_[i,j],minlength=nv)
    def avg(a):
        out=np.zeros_like(a);np.add.at(out,i,a[j]);np.add.at(out,j,a[i]);return out/np.maximum(deg,1)[:,None]
    mask=smooth((mouth[2]-.035-v[:,2])/.018)
    side=smooth((np.abs(v[:,0])-width*.28)/(width*.14))*smooth((eye[2]-.012-v[:,2])/.012)*smooth((v[:,2]-mouth[2]+.018)/.020)
    mask=np.maximum(mask,side*.6)
    protected=np.zeros(nv,bool)
    for k in ['upper_lid_L','lower_lid_L','upper_lid_R','lower_lid_R','upper_lip','lower_lip','nose','ear_L','ear_R']:
        protected[ix[groups[k]]]=True
    mask[protected]=0
    base=v.copy();basec=c.copy()
    for step in range(10):
        v+=np.clip(avg(v)-v,-.00065,.00065)*mask[:,None]*.35
        c+=np.clip(avg(c)-c,-.03,.03)*mask[:,None]*.45
    v=base+np.clip(v-base,-.0012,.0012)
    c=np.clip(basec+np.clip(c-basec,-.12,.12),0,1)
    # Mouth and eyelid openings are real mesh boundaries, not overlay patches.
    all_e=np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1)
    ue,nc=np.unique(all_e,axis=0,return_counts=True);rim=np.unique(ue[nc==1])
    mr=rim[(np.abs(v[rim,0]-mouth[0])<width*.20)&(np.abs(v[rim,2]-mouth[2])<height*.075)&(v[rim,1]<mouth[1]+.012)]
    if len(mr)<8:raise RuntimeError('Mouth aperture boundary not recovered')
    # Neutral mouth: bring opposing real lip rims to a shared curved closure.
    # Keep corners fixed; only the immediate inner lip participates.
    mid=float(np.median(v[mr,2]));mx=float(np.mean(v[mr,0]));half=float(np.max(np.abs(v[mr,0]-mx)))
    ml=np.maximum(0,1-((v[mr,0]-mx)/max(half,1e-5))**2)
    change=(mid-v[mr,2])*.90*ml
    v[mr,2]+=change
    # Rebuild mouth motion as linked jaw / lip / cheek weights; upper jaw fixed.
    q=v.copy();lower=smooth((mid-q[:,2]+.002)/.012)
    front=smooth((mouth[1]+.045-q[:,1])/.045)
    centre=np.exp(-((q[:,0]-mx)/(width*.43))**4)
    neck=smooth((q[:,2]-(mid-.065))/.025)
    jaw_weight=lower*front*centre*neck
    jaw_weight[protected & (q[:,2]>mid+.003)]=0
    jaw_pivot=np.array([mx,mouth[1]+.072,mid+.055])
    jaw_angles={'fun':.085,'A':.14,'I':.025,'U':.035,'E':.07,'O':.10}
    for k,ang in jaw_angles.items():
        rel=q-jaw_pivot
        rot=rel.copy()
        rot[:,1]=rel[:,1]*math.cos(ang)-rel[:,2]*math.sin(ang)
        rot[:,2]=rel[:,1]*math.sin(ang)+rel[:,2]*math.cos(ang)
        jd=(rot-rel)*jaw_weight[:,None]
        # Existing expression contributes lateral lip shape, not arbitrary jaw opening.
        d[k][:,2]=d[k][:,2]*.30
        d[k]+=jd
    # Close eyelid rim itself instead of rendering the former floating blink strips.
    for label in ['L','R']:
        ids=np.unique(np.r_[ix[groups['upper_lid_'+label]],ix[groups['lower_lid_'+label]]])
        er=np.intersect1d(rim,ids)
        if len(er)<6:raise RuntimeError('Eyelid rim missing '+label)
        ez=float(np.median(v[er,2]));ex=float(np.mean(v[er,0]))
        rx=max(.005,np.ptp(v[er,0])*.5)
        affected=np.abs(v[:,0]-ex)<rx*1.6
        w=np.exp(-((v[:,0]-ex)/(rx*1.2))**4-((v[:,2]-ez)/.010)**4)*affected
        w*=smooth((eye[1]+.03-v[:,1])/.025)
        d['blink'][:,2]+= (ez-v[:,2])*w*.75
        d['blink'][er,2]=ez-v[er,2]
        # A subtle forward closure prevents the rim sinking behind the globe.
        d['blink'][er,1]-=.0007
    mesh=bpy.data.meshes.new('ContinuousFace');mesh.from_pydata(v.tolist(),[],f.tolist());mesh.update()
    ob=bpy.data.objects.new('Skin_continuous_with_editable_regions',mesh);bpy.context.collection.objects.link(ob)
    col=mesh.color_attributes.new(name='SourceColor',type='FLOAT_COLOR',domain='POINT')
    col.data.foreach_set('color',np.asarray(c,dtype=np.float32).ravel())
    mat=bpy.data.materials.new('SourceColor_review');mat.use_nodes=True
    nodes=mat.node_tree.nodes;nodes.clear();attr=nodes.new('ShaderNodeVertexColor');attr.layer_name='SourceColor'
    em=nodes.new('ShaderNodeEmission');out=nodes.new('ShaderNodeOutputMaterial')
    mat.node_tree.links.new(attr.outputs['Color'],em.inputs['Color']);mat.node_tree.links.new(em.outputs[0],out.inputs[0]);mesh.materials.append(mat)
    ob.shape_key_add(name='Basis')
    for k in POSES:
        sk=ob.shape_key_add(name=k);sk.data.foreach_set('co',np.asarray(v+d[k],dtype=np.float32).ravel())
    for name,ids in groups.items():ob.vertex_groups.new(name=name).add(np.unique(ix[ids]).tolist(),1.0,'REPLACE')
    for p in mesh.polygons:p.use_smooth=True
    for o in parts:bpy.data.objects.remove(o,do_unlink=True)
    return ob,dict(input_vertices=n,welded_vertices=nv,mouth_boundary_count=len(mr),nonmanifold_edges=int(np.sum(nc>2)),max_local_repair=float(np.max(np.linalg.norm(v-base,axis=1)))),jaw_pivot,jaw_angles

def attach_hair(name,skin):
    sex,num=CAST[name]
    # Existing character-specific candidates for three; heroine candidates
    # are explicitly unapproved alternatives and never presented as original hair.
    if num is None:num=4
    file=repo/'assets/characters/hair-fitted-v1'/f'{sex}_hair_{num:02d}_lod0.glb'
    assert file.is_file(),file
    prev=set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=str(file))
    hs=[o for o in bpy.data.objects if o not in prev and o.type=='MESH']
    assert hs
    p=np.concatenate([coords(o) for o in hs]);s=coords(skin)
    top=s[:,2].max();h=np.ptp(s[:,2]);sc=s[s[:,2]>top-h*.32]
    crown=p[p[:,2]>p[:,2].max()-.10]
    cmin,cmax=crown.min(0),crown.max(0);smin,smax=sc.min(0),sc.max(0)
    sx=(smax[0]-smin[0]+.006)/max(.01,cmax[0]-cmin[0])
    sy=(smax[1]-smin[1]+.006)/max(.01,cmax[1]-cmin[1])
    sz=math.sqrt(sx*sy);scale=np.array([sx,sy,sz])
    shift=(smin+smax)/2-(cmin+cmax)/2*scale;shift[2]=top+.003-cmax[2]*sz
    col=bpy.data.collections.new('Independent_hair_candidate');bpy.context.scene.collection.children.link(col)
    for idx,o in enumerate(hs):
        a=coords(o)*scale+shift
        # Bake transformed positions without modifying the source asset or skin.
        inv=o.matrix_world.inverted()
        for vert,p0 in zip(o.data.vertices,a):vert.co=inv@Vector(p0)
        o.name=f'Hair_{idx:02d}'
        for cl in list(o.users_collection):cl.objects.unlink(o)
        col.objects.link(o)
    return hs,{'hair_source':str(file.relative_to(repo)),'hair_original_match_verified':False,'hair_fit':'scalp-root approximation','license':'Vincent Freelance / CC BY 4.0'}

def render(name,skin,hs):
    sc=bpy.context.scene
    sc.render.engine='BLENDER_EEVEE_NEXT' if bpy.app.version>=(4,2,0) else 'BLENDER_EEVEE'
    sc.render.resolution_x=420;sc.render.resolution_y=520;sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='JPEG';sc.render.image_settings.quality=94
    sc.world=bpy.data.worlds.new('ReviewWorld');sc.world.color=(.20,.20,.20)
    sc.view_settings.view_transform='Standard'
    bpy.ops.object.camera_add();cam=bpy.context.object;sc.camera=cam;cam.data.type='ORTHO'
    bpy.ops.object.light_add(type='AREA',location=(.5,-.6,.65));bpy.context.object.data.energy=60;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=.8
    pts=np.concatenate([coords(skin)]+[coords(o) for o in hs])
    lo,hi=pts.min(0),pts.max(0);center=Vector((lo+hi)/2);extent=max(.24,float(hi[2]-lo[2]),float(hi[0]-lo[0])*1.24)
    cam.data.ortho_scale=extent*1.16
    objects=[o for o in sc.objects if o.type=='MESH' and o.data.shape_keys]
    def pose(k):
        for o in objects:
            for key in list(o.data.shape_keys.key_blocks)[1:]:key.value=float(key.name==k)
    def shot(k,a):
        t=math.radians(a);cam.location=center+Vector((math.sin(t)*1.5,-math.cos(t)*1.5,.02));cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
        pose(k);sc.render.filepath=str(output/f'{name}_{k}_{a}.jpg');bpy.ops.render.render(write_still=True)
    for a in [0,45,90,180]:shot('neutral',a)
    for k in POSES:shot(k,0)
    pose('neutral')

for name in CAST:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    path=root/f'{name}_P230_REVIEW.glb'
    if not path.is_file():raise RuntimeError('Exact P230 input missing: '+name)
    bpy.ops.import_scene.gltf(filepath=str(path))
    objs=[o for o in bpy.context.scene.objects if o.type=='MESH']
    assert len(objs)==36
    for o in objs:assert o.data.shape_keys and set(POSES).issubset({k.name for k in o.data.shape_keys.key_blocks})
    parts=[o for o in objs if o.name in SKIN];assert len(parts)==len(SKIN)
    # Drop the artificial blink overlays and retreating mouth strip.
    for o in objs:
        if o.name.startswith('blink_') or o.name=='closed_mouth_seam':bpy.data.objects.remove(o,do_unlink=True)
    skin,report,pivot,angles=make_skin(parts)
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or not o.name.startswith(('lower_tooth_','tongue')):continue
        inv=o.matrix_world.inverted()
        base=coords(o);rel=base-pivot
        for k,ang in angles.items():
            p=rel.copy();p[:,1]=rel[:,1]*math.cos(ang)-rel[:,2]*math.sin(ang);p[:,2]=rel[:,1]*math.sin(ang)+rel[:,2]*math.cos(ang);p+=pivot
            sk=o.data.shape_keys.key_blocks[k]
            for v,c in zip(sk.data,p):v.co=inv@Vector(c)
    hs,hair=attach_hair(name,skin);report.update(hair)
    for o in bpy.context.scene.objects:
        if o.type=='MESH' and o.data.shape_keys:o.data.shape_keys.animation_data_clear()
    render(name,skin,hs)
    # Author separate synchronized shape-key clips after the static review renders.
    for o in bpy.context.scene.objects:
        if o.type!='MESH' or not o.data.shape_keys:continue
        keys=o.data.shape_keys
        if not set(POSES).issubset({k.name for k in keys.key_blocks}):continue
        ad=keys.animation_data_create()
        for pose_name in POSES:
            act=bpy.data.actions.new(o.name+'_'+pose_name);ad.action=act
            for k in POSES:
                sk=keys.key_blocks[k]
                for frame,value in [(1,0.0),(12,float(k==pose_name)),(25,0.0)]:
                    sk.value=value;sk.keyframe_insert(data_path='value',frame=frame)
            ad.action=None
            track=ad.nla_tracks.new();track.name=pose_name
            track.strips.new(pose_name,1,act)
        for track in ad.nla_tracks:track.mute=True
    bpy.context.scene.frame_set(1)
    # Preserve editable Blender shape keys and separated eye/teeth/tongue/hair.
    bpy.ops.wm.save_as_mainfile(filepath=str(output/f'{name}_P231.blend'))
    # Export morph targets; clips remain editable in the .blend NLA tracks.
    bpy.ops.export_scene.gltf(filepath=str(output/f'{name}_P231_REVIEW.glb'),export_format='GLB',export_morph=True,export_animations=True)
    report.update(character=name,blender_version=bpy.app.version_string,poses=POSES,releaseApproved=False,limitations=['candidate hair not confirmed against original','closure and collision require review','no actual hair physics yet','projected vertex colors, not finished UV/PBR'])
    (output/f'{name}_audit.json').write_text(json.dumps(report,indent=2))
