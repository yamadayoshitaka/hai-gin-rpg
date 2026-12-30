"""Generic scalp-attached 27-ring hair cross-section reconstruction (V10).

Uses anatomy only, never a reference portrait. Source GLB is immutable; retained
fiber topology, UVs, skeleton, skin and all previous morph targets are reused.
A recoverable corrective blend shape records the actual reconstructed geometry.
"""
import argparse,copy,io,json,math
from pathlib import Path
import numpy as np
from PIL import Image
from local_mannequin_v5 import Model,effective
from local_precision_v8 import Scalp
from semantic_face_v6 import hair_layout
from dense_face_controls_v4 import append_sparse_delta
from anatomical_precision_v4 import append_accessor
from audit_anatomy_glb_v4 import read,glb
from audit_glb import audit
from numeric_core import directions,pack
from complete_face_controls import digest

NAME='V10_HAIR_ROOT_SECTION_RECONSTRUCTION'
UNIQUE=np.array([0,2,3,4,5,6],int)
DEFAULT={'section_strength':1.,'root_strength':1.,'root_taper':.70,'broad_width_ratio':.70,'maximum_aspect':5.5,'part_shadow':.18,'root_spread_mm':0.}
LIMITS={'section_strength':(0.,1.),'root_strength':(0.,1.),'root_taper':(.67,1.),'broad_width_ratio':(.66,1.),'maximum_aspect':(4.,12.),'part_shadow':(0.,.35),'root_spread_mm':(0.,7.)}

def profile_values(profile):
    p=dict(DEFAULT)
    if profile:
        if set(profile)-set(LIMITS):raise ValueError('Unknown hair parameter')
        p.update(profile)
    for k,v in p.items():
        lo,hi=LIMITS[k]
        if isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError('Invalid hair parameter '+k)
    return p

def sections(a):
    c=a[:,:,UNIQUE].mean(2)
    d=a-c[:,:,None,:]
    # Repeated seam sample is excluded from the center and principal axes.
    _u,s,vt=np.linalg.svd(d[:,:,UNIQUE],full_matrices=False)
    return c,d,s,vt

def quant(x):return [float(i) for i in np.quantile(x,[0,.1,.5,.9,1])]

def terminal_section_gate(a):
    """Preserve existing distal cross sections around acute thin bends.

    This guard is evaluated from each input strand, never by strand ID. A
    narrow tip at a >20 degree turn may already have closely opposed ring
    surfaces. Thickening or flattening such a corner can create nonadjacent
    triangle overlap even when every triangle keeps its orientation. Keep
    the original section around that turn and blend over three rings.
    """
    c,_,sv,_=sections(a)
    t=np.diff(c,axis=1)
    t/=np.maximum(np.linalg.norm(t,axis=-1,keepdims=True),1e-10)
    bend=np.pad(np.degrees(np.arccos(np.clip(np.sum(t[:,1:]*t[:,:-1],axis=-1),-1.,1.))),((0,0),(1,1)))
    rr=np.arange(a.shape[1])
    # 6 unique-vertex singular lengths (meters): small existing tip section.
    # 2/3 is a physical curve fraction, not an image/character-specific index.
    mask=(bend>20.)&(rr[None,:]>=17)&(sv[:,:,0]<.003)&(sv[:,:,1]<.00045)
    z=np.abs(rr[None,:,None]-rr[None,None,:])
    u=np.clip((z-2)/3,0.,1.);w=u*u*(3-2*u)
    return np.min(np.where(mask[:,None,:],w,1.),axis=-1)

def reconstruct(a,scalp,p):
    c,d,s,vt=sections(a)
    # Smoothly narrow ONLY broad clumps. Fine strands are kept intact. Cross-
    # section major/minor axes vary ring-by-ring without introducing seam splits.
    major=s[:,:,0];minor=s[:,:,1]
    broad=np.clip((major-.0014)/.0020,0.,1.)
    major_scale=1+(p['broad_width_ratio']-1)*broad
    new_major=major*major_scale
    # Rounded elliptical section rather than an extremely thin ribbon.
    minor_scale=np.clip(new_major/np.maximum(minor,1e-10)/p['maximum_aspect'],1.,1.55)
    f=np.linspace(0,1,27)
    root_gate=(np.maximum(1-f/.20,0.))**2
    root_scale=1-(1-p['root_taper'])*broad*root_gate[None,:]
    major_scale*=root_scale
    minor_scale*=root_scale
    major_scale=1+p['section_strength']*(major_scale-1)
    minor_scale=1+p['section_strength']*(minor_scale-1)
    proj_major=np.einsum('frki,fri->frk',d,vt[:,:,0])
    proj_minor=np.einsum('frki,fri->frk',d,vt[:,:,1])
    gate=terminal_section_gate(a)
    out=a+gate[:,:,None,None]*((major_scale-1)[:,:,None,None]*proj_major[:,:,:,None]*vt[:,:,None,0,:]+(minor_scale-1)[:,:,None,None]*proj_minor[:,:,:,None]*vt[:,:,None,1,:])
    # Root center attachment to actual nearest scalp triangle. Mild taper of
    # translation over initial 6 ring spans keeps outer hair silhouette intact.
    root=c[:,0];near=scalp.nearest(root)
    if p['root_spread_mm']:
        # Stagger follicles down each existing flow direction, breaking up one
        # narrow comb-line into multiple neighboring scalp-root rows.
        along=scalp.nearest(c[:,4])-near
        length=np.linalg.norm(along,axis=-1)
        off=np.clip(p['root_spread_mm']*.001/np.maximum(length,1e-9),0.,.70)
        # Stable nonperiodic low-discrepancy distribution; roots never cross
        # from one side to the other solely to imitate a target image.
        fraction=(np.arange(len(root))*.6180339887498949+.31)%1.
        near=scalp.nearest(near+along*(off*fraction)[:,None])
    delta=(near-root)*p['root_strength']
    u=np.minimum(f/.24,1.);w=(1-3*u*u+2*u*u*u)
    out+=w[None,:,None,None]*delta[:,None,None,:]
    return out

def check_sections(a,b,t,scalp,name):
    c,d,s,vt=sections(a);cc,dd,ss,vvt=sections(b)
    ar0=s[:,:,0]/np.maximum(s[:,:,1],1e-12);ar1=ss[:,:,0]/np.maximum(ss[:,:,1],1e-12)
    olddist=np.linalg.norm(scalp.nearest(c[:,0])-c[:,0],axis=-1)
    newdist=np.linalg.norm(scalp.nearest(cc[:,0])-cc[:,0],axis=-1)
    cr,ar=directions(t,a.reshape(-1,3));nc,nar=directions(t,b.reshape(-1,3));ok=ar>5e-11
    # Existing triangle normals are inward by winding, so compare same winding.
    rev=int(np.sum((cr[ok]*nc[ok]).sum(1)<0))
    ratio=float((nar[ok]/ar[ok]).min())
    info={'strands':len(a),'old_root_distance_mm':quant(olddist*1000),'new_root_distance_mm':quant(newdist*1000),
          'old_section_aspect':quant(ar0),'new_section_aspect':quant(ar1),'old_broad_rings_gt8':int((ar0>8).sum()),'new_broad_rings_gt8':int((ar1>8).sum()),
          'guarded_distal_rings':int((terminal_section_gate(a)<1.).sum()),
          'min_triangle_area_ratio_vs_original':ratio,'reversed_triangles_vs_original':rev,
          'maximum_move_mm':float(np.linalg.norm(b-a,axis=-1).max()*1000),'seam_gap_mm':float(np.max(np.linalg.norm(b[:,:,0]-b[:,:,1],axis=-1))*1000),
          'new_zero_area_count':int(np.sum(nar<=5e-11)),'old_zero_area_count':int(np.sum(ar<=5e-11))}
    return info

def new_normals(v,t):
    cr,ar=directions(t,v);n=np.zeros_like(v)
    for i in range(3):np.add.at(n,t[:,i],cr)
    n=n.reshape(-1,27,7,3)
    n[:,:,0]+=n[:,:,1];n[:,:,1]=n[:,:,0]
    n=n.reshape(-1,3)
    return n/np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-20)

def material_profile(d,b,buf,p):
    # Clone only hair albedo; existing UV/normal/roughness texture indices and
    # all other body materials remain preserved. Hair root lies at v=1.
    if not p['part_shadow']:return 0
    mats={pr['material'] for n in d['nodes'] if n.get('name','').startswith('Hair_') and 'mesh' in n for pr in d['meshes'][n['mesh']]['primitives']}
    changed=0
    for mid in sorted(mats):
        source=d['materials'][mid];new=copy.deepcopy(source);pbr=new['pbrMetallicRoughness']
        tex_i=pbr['baseColorTexture']['index'];tex=copy.deepcopy(d['textures'][tex_i]);image=copy.deepcopy(d['images'][tex['source']]);bv=d['bufferViews'][image['bufferView']]
        off=bv.get('byteOffset',0);im=Image.open(io.BytesIO(b[off:off+bv['byteLength']])).convert('RGBA');arr=np.asarray(im).astype(np.float64);h,w=arr.shape[:2]
        # Fine longitudinal shade and root-to-mid gradient; no photo transfer.
        u=np.arange(h)/(h-1);shadow=np.exp(-((1-u)/.16)**2)
        factor=1-p['part_shadow']*shadow
        arr[:,:,:3]*=factor[:,None,None]
        out=Image.fromarray(np.uint8(np.rint(np.clip(arr,0,255))))
        changed+=int(np.any(np.asarray(out)!=np.asarray(im),axis=-1).sum())
        data=io.BytesIO();out.save(data,format='PNG');bb=data.getvalue()
        buf.extend(b'\0'*(-len(buf)%4));o=len(buf);buf.extend(bb)
        d['bufferViews'].append({'buffer':0,'byteOffset':o,'byteLength':len(bb)})
        image['bufferView']=len(d['bufferViews'])-1;image['mimeType']='image/png'
        image['name']='V10_HairRootAlbedo'
        tex['source']=len(d['images']);d['images'].append(image)
        pbr['baseColorTexture']['index']=len(d['textures']);d['textures'].append(tex)
        # Retain texture RGB but reduce artificial wide specular glints on
        # clumps; glTF specular extension is already present in original.
        name=new['name'];new['name']=name+'__V10_Anatomic'
        new['extensions']['KHR_materials_specular']['specularFactor']*=1-.25*(p['part_shadow']/.18)
        new['normalTexture']['scale']*=1-p['part_shadow']
        target=len(d['materials']);d['materials'].append(new)
        for n in d['nodes']:
            if n.get('name','').startswith('Hair_') and 'mesh' in n:
                for pr in d['meshes'][n['mesh']]['primitives']:
                    if pr['material']==mid:pr['material']=target
    return changed

def run(source,output,report,profile=None):
    source,output,report=map(Path,(source,output,report))
    if output.exists() or report.exists():raise ValueError('Fresh output required')
    p=profile_values(profile);m=Model(source);scalp=Scalp(effective(m,'ContinuousBody'),m.t['ContinuousBody'])
    check={};buf=bytearray(m.b)
    old_mesh={n:copy.deepcopy(x) for n,x in m.mesh.items()}
    old_skins=copy.deepcopy(m.d['skins']);old_nodes=copy.deepcopy(m.d['nodes'])
    old_schema=copy.deepcopy(m.d['extras'].get('v4_numeric_schema'))
    for n in m.mesh:
        if not n.startswith('Hair_'):continue
        if NAME in m.mesh[n].get('extras',{}).get('targetNames',[]):raise ValueError('V10 hair stage already installed; restart from pre-stage source')
        old=effective(m,n);a=hair_layout(old,m.t[n])
        b=reconstruct(a,scalp,p)
        info=check_sections(a,b,m.t[n],scalp,n);check[n]=info
        if info['seam_gap_mm']>1e-6 or info['new_zero_area_count']>info['old_zero_area_count'] or info['reversed_triangles_vs_original'] or info['min_triangle_area_ratio_vs_original']<.32:
            raise ValueError('Hair deformation rejected: '+n+': '+str(info))
        delta=b.reshape(-1,3)-old
        if np.max(abs(delta))<1e-10:continue
        mesh=m.mesh[n];append_sparse_delta(m.d,buf,mesh,NAME,delta);mesh['weights'][-1]=1.
        # Store an actual target-normal stream (welded at UV seam).
        pr=mesh['primitives'][0];on=read(m.d,m.b,pr['attributes']['NORMAL']).astype(float)
        for j,w in enumerate(mesh['weights'][:-1]):
            td=pr['targets'][j]
            if w and 'NORMAL' in td:on+=float(w)*read(m.d,m.b,td['NORMAL'])
        nn=new_normals(b.reshape(-1,3),m.t[n])
        pr['targets'][-1]['NORMAL']=append_accessor(m.d,buf,(nn-on).astype('<f4'))
    changed=material_profile(m.d,m.b,buf,p)
    m.d['extras']['v10_hair_formative']={'profile':p,'limits':LIMITS,'target':NAME,'approved':False,'reference_images_used':False,'method':'6-unique-vertex elliptical cross-section and intrinsic scalp surface attachment; acute thin distal-bend section preservation'}
    pack(m.d,buf,output);a=audit(output)
    if a['errors']:raise ValueError(str(a['errors']))
    d,b=glb(output);assert bytes(b[:len(m.b)])==bytes(m.b)
    assert old_skins==d['skins'] and old_nodes==d['nodes'] and old_schema==d['extras'].get('v4_numeric_schema')
    new_mesh={n['name']:d['meshes'][n['mesh']] for n in d['nodes'] if 'mesh' in n}
    readback={}
    for n,om in old_mesh.items():
        nm=new_mesh[n];op=om['primitives'][0];pr=nm['primitives'][0]
        assert op['attributes']==pr['attributes'] and op['indices']==pr['indices']
        assert op.get('targets',[])==pr.get('targets',[])[:len(op.get('targets',[]))]
        assert om.get('weights',[])==nm.get('weights',[])[:len(om.get('weights',[]))]
        if not n.startswith('Hair_'):assert om==nm;continue
        v=read(d,b,pr['attributes']['POSITION']).astype(float)
        for w,t in zip(nm.get('weights',[]),pr.get('targets',[])):
            if w:v+=float(w)*read(d,b,t['POSITION'])
        aa=hair_layout(v,m.t[n]);c,_,s,_=sections(aa)
        rootdist=np.linalg.norm(scalp.nearest(c[:,0])-c[:,0],axis=-1)*1000
        readback[n]={'max_root_distance_mm':float(rootdist.max()),'broad_rings_gt8':int((s[:,:,0]/np.maximum(s[:,:,1],1e-12)>8).sum())}
        if p['root_strength']==1. and rootdist.max()>.001:raise ValueError('Serialized root attachment failed '+n)
    result={'output_sha256':digest(output),'source_sha256':digest(source),'profile':p,'geometry':check,'hair_albedo_changed_pixels':changed,'structure':a,
            'serialized_geometry':readback,'old_binary_identical':True,'all_old_bindings_preserved':True,'approved':False,'reference_images_used':False,
            'limitations':['sampled triangle checks relative to original, not global fiber intersections','morph field evaluated at supplied base/profile; legacy arbitrary combinations need revalidation']}
    report.write_text(json.dumps(result,ensure_ascii=False,indent=2));return result

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    for k in ('source','output','report'):ap.add_argument(k)
    ap.add_argument('--profile');args=ap.parse_args();p=json.loads(Path(args.profile).read_text()) if args.profile else None
    print(json.dumps(run(args.source,args.output,args.report,p),ensure_ascii=False,indent=2))
