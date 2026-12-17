"""CPU multi-view character candidate engine. No runtime AI/API. Fail closed."""
import argparse, hashlib, json, os, platform, resource, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import jsonschema
from features import extract

HERE=Path(__file__).resolve().parent
VIEWS=('front','right','back','left')
VERSION='1.0.0-dev'
def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path, value):
    path=Path(path); tmp=path.with_suffix(path.suffix+'.tmp')
    tmp.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf8'); tmp.replace(path)
def validate(m):
    jsonschema.validate(m,json.loads((HERE/'schema.json').read_text()))
    p={v['id']:v for v in m.get('parts',[])}
    if len(p)!=len(m.get('parts',[])): raise ValueError('duplicate part ID')
    for k in p:
        seen=set(); q=k
        while q is not None:
            if q in seen or q not in p: raise ValueError('part cycle or missing parent: '+k)
            seen.add(q); q=p[q].get('parent_id')
def largest(mask):
    labels,n=ndi.label(mask)
    if n==0: raise ValueError('empty foreground')
    counts=np.bincount(labels.ravel()); counts[0]=0
    idx=counts.argmax(); return labels==idx
def bbox(mask):
    y,x=np.where(mask)
    if len(x)==0: raise ValueError('empty foreground')
    return np.array([x.min(),y.min(),x.max()+1,y.max()+1])
def segment(rgb):
    # Robust spatial border-background estimate; NOT a semantic model.
    h,w=rgb.shape[:2]; a=rgb.astype(np.float32)
    border=np.concatenate([a[:2].reshape(-1,3),a[-2:].reshape(-1,3),a[:,:2].reshape(-1,3),a[:,-2:].reshape(-1,3)])
    bg=np.median(border,axis=0)
    dist=np.linalg.norm(a-bg,axis=2)
    bdist=np.linalg.norm(border-bg,axis=1)
    threshold=float(np.clip(np.quantile(bdist,.55)*2.5+8,13,42))
    # Strong foreground seeds; weaker connected pixels retain pale hair.
    seed=dist>threshold*1.5
    possible=dist>threshold*.72
    candidate=ndi.binary_propagation(seed,mask=possible)
    candidate=ndi.binary_closing(candidate,iterations=1)
    mask=largest(candidate)
    mask=ndi.binary_fill_holes(mask) & ~((dist<threshold*.35)&~ndi.binary_erosion(mask,iterations=3))
    mask=largest(mask)
    return mask,{'method':'border_color_hysteresis_connected_component','threshold':threshold,'background_rgb':bg.tolist(),'semantic':False}
def auto_views(rgb):
    # Four separated subjects on one horizontal row. Ambiguity requires a layout.
    a=rgb.astype(float); bg=np.median(np.concatenate([a[:4].reshape(-1,3),a[-4:].reshape(-1,3)]),axis=0)
    fg=np.linalg.norm(a-bg,axis=2)>35
    fg=ndi.binary_closing(fg,iterations=2)
    labs,n=ndi.label(fg); h,w=fg.shape
    candidates=[]
    for sy,sx in (o for o in ndi.find_objects(labs) if o is not None):
        if sy.stop-sy.start>h*.35 and sx.stop-sx.start>w*.035 and sx.stop-sx.start<w*.35:
            if 0<sx.start and sx.stop<w and 0<sy.start and sy.stop<h:
                candidates.append((sx.start,sy.start,sx.stop,sy.stop))
    candidates.sort()
    if len(candidates)!=4 or max(c[1] for c in candidates)-min(c[1] for c in candidates)>h*.07 or max(c[3] for c in candidates)-min(c[3] for c in candidates)>h*.07:
        raise ValueError('automatic panel detection ambiguous; supply four pixel rectangles')
    if any(a[2]>=b[0] for a,b in zip(candidates,candidates[1:])): raise ValueError('overlapping panels')
    return {name:{'rect':[max(0,x0-4),max(0,y0-4),min(w,x1+4),min(h,y1+4)]} for name,(x0,y0,x1,y1) in zip(VIEWS,candidates)}
def analyze(m,root,out,n):
    imagepath=root/m['source']['image']; img=np.asarray(Image.open(imagepath).convert('RGB'))
    h,w=img.shape[:2]; views=m['source'].get('views') or auto_views(img)
    result={}; fields={}; normalized={}; colors={}; (out/'analysis').mkdir(exist_ok=True)
    for view in VIEWS:
        spec=views[view]; x0,y0,x1,y1=spec['rect']
        if not (0<=x0<x1<=w and 0<=y0<y1<=h): raise ValueError('invalid crop '+view)
        rgb=img[y0:y1,x0:x1].copy()
        if 'mask' in spec:
            mask=np.asarray(Image.open(root/spec['mask']).convert('L'))>127
            if mask.shape!=rgb.shape[:2]: raise ValueError('mask must match crop dimensions')
            info={'method':'provided_mask','semantic':False}
        else: mask,info=segment(rgb)
        xA,yA,xB,yB=bbox(mask); span=float(spec.get('ground_px',yB-1)-spec.get('top_px',yA))
        origin=float(spec.get('origin_x_px',(xA+xB-1)/2))
        ground=float(spec.get('ground_px',yB-1))
        if span<32: raise ValueError('insufficient usable native pixels '+view)
        margin=max(4,round(n*.04)); scale=(n-1-2*margin)/span; center=(n-1)/2; zground=n-1-margin
        yy,xx=np.mgrid[:n,:n]; sx=(xx-center)/scale+origin; sy=(yy-zground)/scale+ground
        norm=ndi.map_coordinates(mask.astype(float),[sy,sx],order=0,mode='constant',cval=0)>0.5
        if norm[:,[0,-1]].any() or norm[[0,-1],:].any(): raise ValueError('normalized subject clipped '+view)
        field=ndi.distance_transform_edt(norm)-ndi.distance_transform_edt(~norm)
        fields[view]=field.astype(np.float32); normalized[view]=norm
        colors[view]=np.stack([ndi.map_coordinates(rgb[:,:,i].astype(float),[sy,sx],order=1,mode='nearest') for i in range(3)],-1).astype(np.uint8)
        Image.fromarray(np.dstack([rgb,mask.astype(np.uint8)*255])).save(out/'analysis'/f'{view}_native.png')
        Image.fromarray(norm.astype(np.uint8)*255).save(out/'analysis'/f'{view}_mask.png')
        keypoints,dense=extract(rgb,mask)
        np.savez_compressed(out/'analysis'/f'{view}_structure_tensor.npz',**dense)
        semantic_counts={}
        if 'semantic_model' in m['source']:
            from semantic import infer
            sm=infer(rgb,m['source']['semantic_model'],root)
            for i,(name,pm) in enumerate(sm.items()):
                Image.fromarray((pm&mask).astype(np.uint8)*255).save(out/'analysis'/f'{view}_semantic_{i}.png')
                semantic_counts[name]={'mask_file':f'{view}_semantic_{i}.png','pixels':int((pm&mask).sum()),'provenance':'model_prediction_unverified'}
        # Dense per-row observed intervals, retaining internal gaps and native pixel coordinates.
        runs=[]
        for y,row in enumerate(mask):
            changes=np.flatnonzero(np.diff(np.r_[False,row,False]))
            if len(changes): runs.append([int(y+y0),[[int(a+x0),int(b+x0)] for a,b in changes.reshape(-1,2)]])
        touches=bool(mask[[0,-1],:].any() or mask[:,[0,-1]].any())
        result[view]={'rect_px':spec['rect'],'native_shape_px':[rgb.shape[1],rgb.shape[0]],'bbox_sheet_px':[int(xA+x0),int(yA+y0),int(xB+x0),int(yB+y0)],'height_px':span,'foreground_pixels':int(mask.sum()),'native_row_intervals':runs,'projection':{'type':'assumed_orthographic','origin_crop_x':origin,'ground_crop_y':ground,'pixels_to_grid':scale,'grid_origin':[center,zground]},'segmentation':info,'touches_crop':touches,'nonsemantic_keypoints_sheet_px':[[k[0]+x0,k[1]+y0,k[2],k[3]] for k in keypoints],'semantic_predictions':semantic_counts}
    write(out/'analysis.json',{'engine_version':VERSION,'source_sha256':digest(imagepath),'native_size_px':[w,h],'view_order':list(VIEWS),'views':result,'calibration':'bbox height and center; camera and pose not independently solved','confidence':'unrated; segmentation not verified against ground truth'})
    return fields,normalized,colors,result
def volume(fields,offset,sigma):
    f,r,b,l=(fields[k] for k in VIEWS)
    # volume axes are (z,y,x); front image x increasing, right image y increasing
    a=np.minimum(f,b[:,::-1]); c=np.minimum(r,l[:,::-1])
    inside=np.minimum(a[:,None,:],c[:,:,None])+offset
    if sigma: inside=ndi.gaussian_filter(inside,sigma)
    inside[[0,-1],:,:]=-10; inside[:,[0,-1],:]=-10; inside[:,:,[0,-1]]=-10
    return inside
def iou(a,b):
    return float(np.count_nonzero(a&b)/max(1,np.count_nonzero(a|b)))
def project_volume(v):
    return dict(front=v.any(1),right=v.any(2),back=v.any(1)[:,::-1],left=v.any(2)[:,::-1])
def surface_nets(phi):
    # Surface nets: one interpolated vertex per crossing cell; faces on sign-changing grid edges.
    shape=np.array(phi.shape)-1
    corners=np.array([(z,y,x) for z in (0,1) for y in (0,1) for x in (0,1)])
    blocks=[phi[z:z+shape[0],y:y+shape[1],x:x+shape[2]] for z,y,x in corners]
    lo=np.minimum.reduce(blocks); hi=np.maximum.reduce(blocks)
    cell=np.argwhere((lo<0)&(hi>=0)); idx=np.full(tuple(shape),-1,dtype=np.int32)
    if not len(cell): raise ValueError('empty reconstructed volume')
    vals=np.stack([b[tuple(cell.T)] for b in blocks],axis=1); pts=np.zeros((len(cell),3)); count=np.zeros(len(cell))
    for i in range(8):
        for j in range(i+1,8):
            if np.abs(corners[i]-corners[j]).sum()!=1: continue
            cross=(vals[:,i]>=0)!=(vals[:,j]>=0)
            t=vals[cross,i]/(vals[cross,i]-vals[cross,j])
            pts[cross]+=corners[i]+t[:,None]*(corners[j]-corners[i]); count[cross]+=1
    pts=cell+pts/count[:,None];idx[tuple(cell.T)]=np.arange(len(cell))
    faces=[]
    for axis in range(3):
        oth=[k for k in range(3) if k!=axis]
        A=np.take(phi,range(phi.shape[axis]-1),axis=axis); B=np.take(phi,range(1,phi.shape[axis]),axis=axis)
        e=np.argwhere((A>=0)!=(B>=0))
        keep=np.ones(len(e),bool)
        for k in oth: keep&=(e[:,k]>0)&(e[:,k]<phi.shape[k]-1)
        e=e[keep]; ring=[]
        for a,b in [(0,0),(-1,0),(-1,-1),(0,-1)]:
            q=e.copy();q[:,oth[0]]+=a;q[:,oth[1]]+=b;ring.append(idx[tuple(q.T)])
        ring=np.stack(ring,axis=1); ring=ring[(ring>=0).all(axis=1)]
        faces.extend(ring.tolist())
    return pts,np.asarray(faces,dtype=np.int32)
def nonmanifold_count(faces):
    edge=np.concatenate([np.stack([faces[:,j],faces[:,(j+1)%faces.shape[1]]],axis=1) for j in range(faces.shape[1])])
    edge.sort(axis=1); _,counts=np.unique(edge,axis=0,return_counts=True)
    return int(np.count_nonzero(counts!=2))
def tetra_surface(phi):
    # Fixed, face-consistent decomposition of each cube (Freudenthal triangulation).
    # Vertex identity is the grid edge, not rounded floating-point position.
    shape=np.array(phi.shape)-1
    corners=np.array([(z,y,x) for z in (0,1) for y in (0,1) for x in (0,1)])
    blocks=[phi[z:z+shape[0],y:y+shape[1],x:x+shape[2]] for z,y,x in corners]
    cells=np.argwhere((np.minimum.reduce(blocks)<0)&(np.maximum.reduce(blocks)>=0))
    vals=np.stack([b[tuple(cells.T)] for b in blocks],axis=1)
    vertices=[];faces=[];edges={}
    shape=phi.shape
    def point(c,v,i,j):
        a=tuple(c+corners[i]);b=tuple(c+corners[j])
        key=tuple(sorted((np.ravel_multi_index(a,shape),np.ravel_multi_index(b,shape))))
        if key not in edges:
            va=float(v[i]);vb=float(v[j])
            if abs(va)<1e-8:va=1e-8 if va>=0 else -1e-8
            if abs(vb)<1e-8:vb=1e-8 if vb>=0 else -1e-8
            t=va/(va-vb);edges[key]=len(vertices);vertices.append((c+corners[i]+t*(corners[j]-corners[i])).tolist())
        return edges[key]
    for tetra in [(0,1,3,7),(0,1,5,7),(0,2,3,7),(0,2,6,7),(0,4,5,7),(0,4,6,7)]:
        ids=np.flatnonzero((vals[:,tetra]>=0).any(axis=1)&(vals[:,tetra]<0).any(axis=1))
        for k in ids:
            c,v=cells[k],vals[k]
            p=[i for i in tetra if v[i]>=0];m=[i for i in tetra if v[i]<0]
            if len(p)==1: faces.append([point(c,v,p[0],j) for j in m])
            elif len(m)==1:faces.append([point(c,v,i,m[0]) for i in p])
            else:
                a,b,d,e=[point(c,v,i,j) for i,j in [(p[0],m[0]),(p[0],m[1]),(p[1],m[1]),(p[1],m[0])]]
                faces.extend([[a,b,d],[a,d,e]])
    return np.array(vertices),np.array(faces,dtype=np.int32)
def raster(pts,faces,n,view):
    z,y,x=pts.T
    if view=='front':u=x
    elif view=='back':u=n-1-x
    elif view=='right':u=y
    elif view=='left':u=n-1-y
    else:
        angle=float(view);u=(x-(n-1)/2)*np.cos(angle)+(y-(n-1)/2)*np.sin(angle)+(n-1)/2
    im=Image.new('1',(n,n));draw=ImageDraw.Draw(im)
    p=np.stack([u,z],axis=1)
    for face in faces: draw.polygon([tuple(k) for k in np.round(p[face]).astype(int)],fill=1)
    return np.asarray(im,dtype=bool)
def regress(fields,masks,n,limit,out):
    base=[(0,0),(.4,.65),(.8,.65),(-.25,.65),(1.2,.8),(.1,1),(-.6,0),(1.5,1),(.5,1.3),(0,1.3),(2,1.4),(-1,.5)]
    history=[]; best=None
    for off,sig in base[:limit]:
        phi=volume(fields,off,sig)
        # Evaluate the actual extracted surface, not just the input silhouettes.
        pts,faces=surface_nets(phi)
        sc={k:iou(raster(pts,faces,n,k),masks[k]) for k in VIEWS}
        score=(min(sc.values()),np.mean(list(sc.values())))
        adopt=best is None or score>best[0]
        history.append({'offset_grid':off,'sigma_grid':sig,'iou':sc,'accepted':bool(adopt)})
        if adopt: best=(score,pts,faces,off,sig)
    _,pts,faces,off,sig=best
    topology={'surface_nets_invalid_edges':nonmanifold_count(faces),'fallback':False}
    if topology['surface_nets_invalid_edges']:
        pts,faces=tetra_surface(volume(fields,off,sig));topology.update(fallback=True,tetra_invalid_edges=nonmanifold_count(faces))
    write(out/'regression.json',{'topology':topology,'objective':'lexicographic min and mean projected mesh IoU','history':history,'best':{'offset_grid':off,'sigma_grid':sig}})
    return pts,faces
def comparison(pts,faces,masks,n,out):
    (out/'review').mkdir(exist_ok=True); scores={}
    for k in VIEWS:
        pred=raster(pts,faces,n,k); ref=masks[k]; scores[k]=iou(pred,ref); a=np.zeros((n,n,3),np.uint8)
        a[ref&pred]=[210,210,210];a[ref&~pred]=[240,75,75];a[pred&~ref]=[45,160,255]
        Image.fromarray(a).save(out/'review'/f'{k}_difference.png')
    for name,angle in [('diagonal_fr',np.pi/4),('diagonal_br',3*np.pi/4),('diagonal_bl',5*np.pi/4),('diagonal_fl',7*np.pi/4)]:
        Image.fromarray(raster(pts,faces,n,str(angle)).astype(np.uint8)*255).save(out/'review'/f'{name}_unobserved.png')
    for name in ('top','bottom'):
        a=pts.copy();a[:,0]=pts[:,1];a[:,1]=pts[:,0]
        Image.fromarray(raster(a,faces,n,'front').astype(np.uint8)*255).save(out/'review'/f'{name}_unobserved.png')
    return scores
def run(config,out,blender,resume=False):
    t=time.monotonic();config=config.resolve();out=out.resolve();out.mkdir(parents=True,exist_ok=True)
    if config==out/'input.json': raise ValueError('output must differ from input')
    m=json.loads(config.read_text());validate(m);root=config.parent
    deps=[root/m['source']['image']]+([root/m['source']['semantic_model']['path']] if 'semantic_model' in m['source'] else [])+[root/v['mask'] for v in m['source'].get('views',{}).values() if 'mask' in v]
    fingerprint=hashlib.sha256((''.join(digest(p) for p in [config,*deps,HERE/'engine.py',HERE/'schema.json',HERE/'export.py',HERE/'features.py',HERE/'semantic.py'])).encode()).hexdigest()
    fingerprint=hashlib.sha256((fingerprint+platform.python_version()+np.__version__+subprocess.check_output([blender,'--version'],text=True).splitlines()[0]).encode()).hexdigest()
    if resume and (out/'status.json').exists():
        old=json.loads((out/'status.json').read_text())
        if old.get('state')=='candidate_only' and old.get('fingerprint')==fingerprint and old.get('artifacts') and all((out/k).is_file() and digest(out/k)==v for k,v in old['artifacts'].items()):
            print('Verified cached candidate; no re-generation.');return
    status={'version':VERSION,'fingerprint':fingerprint,'state':'running','auto_register':False}
    write(out/'status.json',status);write(out/'input.json',m)
    n=m.get('settings',{}).get('resolution',160)
    try:
        fields,masks,colors,observations=analyze(m,root,out,n)
        pts,faces=regress(fields,masks,n,m.get('settings',{}).get('max_candidates',6),out)
        scores=comparison(pts,faces,masks,n,out)
        height=m.get('body',{}).get('height_m',1.7);span=n-1-2*max(4,round(n*.04))
        z,y,x=pts.T;center=(n-1)/2
        xyz=np.stack([x-center,y-center,n-1-max(4,round(n*.04))-z],axis=1)*height/span
        # Observed projected colors only; this preview is NOT delighted PBR or true UV texture.
        col=[]
        for k in VIEWS:
            u={'front':x,'back':n-1-x,'right':y,'left':n-1-y}[k]
            col.append(colors[k][np.clip(np.rint(z),0,n-1).astype(int),np.clip(np.rint(u),0,n-1).astype(int)])
        color=np.mean(col,axis=0).astype(np.uint8)
        write(out/'geometry.json',{'schema':'silver-reign.geometry-candidate.v1','character_id':m['character_id'],'units':'m','coordinate_system':'x front screen-right,y forward,z up','source_fingerprint':fingerprint,'height_m':height,'height_provenance':'provided' if 'height_m' in m.get('body',{}) else 'assumed','parts':[{'id':'observed-envelope','kind':'unsegmented_outer_envelope','parent_id':None,'vertices':xyz.round(7).tolist(),'quads':faces.tolist(),'vertex_rgb':color.tolist(),'provenance':'visual_hull_inference'}],'declared_parts':m.get('parts',[]),'camera_assumptions':{k:v['projection'] for k,v in observations.items()}})
        cmd=[blender,'-b','-t','4','--python-exit-code','1','-P',str(HERE/'export.py'),'--',str(out)]
        with open(out/'blender.log','w') as log: subprocess.run(cmd,check=True,stdout=log,stderr=subprocess.STDOUT,timeout=240)
        exported=json.loads((out/'mesh_audit.json').read_text())
        # Re-evaluate exported LOD geometry in the same calibrated camera coordinate system.
        lod_scores={}
        for lod in range(4):
            data=json.loads((out/f'lod{lod}_surface.json').read_text());v=np.array(data['vertices']);f=np.array(data['triangles'])
            q=np.stack([n-1-max(4,round(n*.04))-v[:,2]*span/height,v[:,1]*span/height+center,v[:,0]*span/height+center],axis=1)
            lod_scores[f'LOD{lod}']={k:iou(raster(q,f,n,k),masks[k]) for k in VIEWS}
            if lod==0:
                comparison(q,f,masks,n,out)
        gates={'silhouette_95':all(v>=m.get('settings',{}).get('min_iou',.95) for v in lod_scores['LOD0'].values()),'native_segmentation_verified':False,'semantic_parts_verified':False,'landmarks_verified':False,'rig_and_dynamic_verified':False,'material_and_license_verified':False,'mobile_verified':False,'independent_character_validated':False,'mesh_closed':all(a['boundary_edges']==0 and a['nonmanifold_edges']==0 and a['zero_area_faces']==0 for a in exported)}
        audit={'static_source_iou':lod_scores['LOD0'],'pre_export_iou':scores,'lod_iou':lod_scores,'mesh':exported,'unobserved_views':'six estimated only; no reference score','gates':gates,'auto_register':all(gates.values()),'elapsed_s':round(time.monotonic()-t,3),'peak_python_rss_kib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,'python':platform.python_version(),'numpy':np.__version__}
        write(out/'quality.json',audit);status.update(state='candidate_only',quality='quality.json',blocked=[k for k,v in gates.items() if not v],artifacts={p.name:digest(p) for p in [out/'analysis.json',out/'geometry.json',out/'regression.json',out/'quality.json',*[out/f'character_LOD{i}.glb' for i in range(4)]]});write(out/'status.json',status)
        print(json.dumps({'state':status['state'],'iou':audit['static_source_iou'],'gates':gates},ensure_ascii=False))
    except Exception as e:
        status.update(state='failed',error=str(e));write(out/'status.json',status);raise
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('config',type=Path);p.add_argument('--out',type=Path,required=True);p.add_argument('--blender',default='blender');p.add_argument('--resume',action='store_true');a=p.parse_args();run(a.config,a.out,a.blender,a.resume)
