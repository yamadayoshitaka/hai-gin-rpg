"""CPU four-view visual-hull candidate builder. Z up, x right, y depth.
Only axis-aligned orthographic images with comparable neutral pose are supported.
No semantic AI model: optional annotated color masks, otherwise appearance regions.
"""
import argparse, hashlib, json, math, struct, time
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from scipy.interpolate import RBFInterpolator
from PIL import Image

VIEWS=('front','right','back','left')

def read_image(path):
    im=Image.open(path).convert('RGBA')
    if max(im.size)>4096 or min(im.size)<32: raise ValueError('unsupported input dimensions')
    return np.asarray(im)

def foreground(im,threshold=24):
    rgb=im[:,:,:3].astype(float)
    if np.any(im[:,:,3]<128):
        mask=im[:,:,3]>=128; method='alpha'
    else:
        border=np.concatenate([rgb[0],rgb[-1],rgb[:,0],rgb[:,-1]])
        bg=np.median(border,axis=0)
        dist=np.linalg.norm(rgb-bg,axis=2)
        mask=dist>threshold; method='border_color'
        # Keep small but nearby details; reject disconnected background marks.
        labels,n=ndi.label(mask)
        counts=np.bincount(labels.ravel());counts[0]=0
        if n:
            keep=counts>=max(8,counts.max()*.006);keep[0]=False;mask=keep[labels]
        mask=ndi.binary_fill_holes(ndi.binary_closing(mask,iterations=1))
    if mask.sum()<32 or mask.mean()>.95:raise ValueError('foreground uncertain: supply alpha or explicit masks')
    return mask,method

def normalize(im,mask,size,flip=False,target_h=None):
    yy,xx=np.where(mask); box=(int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1))
    x,y,r,b=box; h=target_h or size-4; w=max(1,round((r-x)*h/(b-y)))
    if w>size-2:raise ValueError('width exceeds normalized grid: use larger x/y canvas or rescale')
    rgb=np.array(Image.fromarray(im[y:b,x:r,:3]).resize((w,h),Image.Resampling.BILINEAR))
    m=np.array(Image.fromarray(mask[y:b,x:r]).resize((w,h),Image.Resampling.NEAREST))
    if flip:rgb=rgb[:,::-1];m=m[:,::-1]
    canvas=np.zeros((size,size),bool); col=np.zeros((size,size,3),np.uint8); off=(size-w)//2
    top=(size-h)//2;canvas[top:top+h,off:off+w]=m;col[top:top+h,off:off+w]=rgb
    return canvas,col,box

def signed(mask):return ndi.distance_transform_edt(mask)-ndi.distance_transform_edt(~mask)
def iou(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
def proj(v):return [v.any(1),v.any(2),v.any(1),v.any(2)] # z,y,x
def scores(v,m):return [iou(p,t) for p,t in zip(proj(v),m)]
def merit(s):return .5*min(s)+.5*sum(s)/4
def component(v):
    l,n=ndi.label(v)
    if not n:return v
    c=np.bincount(l.ravel());c[0]=0
    # Retain small physically detached parts, suppress only tiny islands.
    return (c[l]>=max(4,c.max()*.001))&(l>0)

def reconstruct(masks):
    d=[signed(x) for x in masks]
    f,b=d[0],d[2];r,l=d[1],d[3]
    field=np.minimum(np.minimum(f,b)[:,None,:],np.minimum(r,l)[:,:,None])
    baseline=component(field>0)
    if not baseline.any():raise ValueError('inconsistent projections: no overlapping hull')
    best=baseline;before=scores(best,masks);bestscore=merit(before);hist=[]
    # Relax intersection where opposite projections disagree; test with reference render.
    for weight in (0,.25,.5,.75,1):
        x=(1-weight)*np.minimum(f,b)+weight*np.maximum(f,b)
        y=(1-weight)*np.minimum(r,l)+weight*np.maximum(r,l)
        fld=np.minimum(x[:,None,:],y[:,:,None])
        for shift in (-.75,0,.75):
            candidate=component(fld>shift)
            if not candidate.any():continue
            s=scores(candidate,masks);q=merit(s)
            accept=q>bestscore+1e-9 and min(s)>=min(scores(best,masks))-1e-9
            hist.append({'weight':weight,'threshold':shift,'iou':s,'accepted':bool(accept)})
            if accept:best,bestscore=candidate,q
    return best,before,scores(best,masks),hist

def region_labels(colors,mask,palette,max_error=48):
    # Palette supplies category-specific semantic labels for reviewed flat-color
    # annotations; RGB input only offers appearance candidates, never semantic truth.
    names=list(palette)
    if not names:return np.zeros(mask.shape,np.int16),[]
    if len(names)>16:raise ValueError("palette limited to 16 regions")
    p=np.asarray([palette[n] for n in names],float)
    if p.shape!=(len(names),3) or not np.isfinite(p).all() or (p<0).any() or (p>255).any():raise ValueError('invalid palette')
    delta=np.linalg.norm(colors[:,:,None,:].astype(float)-p[None,None,:,:],axis=3)
    labels=(delta.argmin(2)+1).astype(np.int16)
    labels[(delta.min(2)>max_error)|~mask]=0
    return labels,names

def match_parts(v,labels,names):
    # Backproject labels only from a visible surface, not through occluded layers.
    votes=np.zeros(v.shape+(len(names)+1,),np.uint8)
    for i,label in enumerate(labels):
        axis=1 if i%2==0 else 2
        q=np.flip(v,axis=axis) if i>=2 else v
        ix=q.argmax(axis=axis)
        if i>=2:ix=v.shape[axis]-1-ix
        a,b=np.indices(label.shape)
        coords=(a,ix,b) if axis==1 else (a,b,ix)
        ok=v[coords]&(label>0)
        np.add.at(votes,tuple(x[ok] for x in coords)+(label[ok],),1)
    top=votes.max(3); winner=votes.argmax(3);ties=(votes==top[:,:,:,None]).sum(3)>1
    winner[(top==0)|ties|~v]=0
    parts=[]
    for i,name in enumerate(names,1):
        pts=np.argwhere(winner==i)
        if not len(pts):continue
        views=[VIEWS[j] for j,m in enumerate(labels) if (m==i).any()]
        parts.append({'id':name,'visible_surface_voxels':len(pts),'views':views,'bounds_zyx_grid':[pts.min(0).tolist(),pts.max(0).tolist()],'confidence_kind':'palette evidence only'})
    return winner,parts

def surface(v):
    # Shared integer vertices across voxel faces; outward winding in XYZ, Z-up.
    # Coordinate z is flipped because image row increases downward.
    occ=np.pad(v,1); corners=[]; polys=[]
    for axis in range(3):
        tang=[i for i in range(3) if i!=axis]
        for sign in (-1,1):
            sl=[slice(1,-1)]*3;sl[axis]=slice(0,-2) if sign<0 else slice(2,None)
            pts=np.argwhere(v&~occ[tuple(sl)])
            if not len(pts):continue
            quad=np.repeat(pts[:,None,:],4,axis=1)
            quad[:,:,axis]+=int(sign>0)
            for j,(u,w) in enumerate(((0,0),(1,0),(1,1),(0,1))):
                quad[:,j,tang[0]]+=u;quad[:,j,tang[1]]+=w
            xyz=quad[:,:,::-1].copy();xyz[:,:,2]=v.shape[0]-xyz[:,:,2]
            n=np.cross(xyz[0,1]-xyz[0,0],xyz[0,2]-xyz[0,0])
            target=np.zeros(3);target[2-axis]=sign*(-1 if axis==0 else 1)
            if n@target<0:xyz=xyz[:,[0,3,2,1]]
            corners.append(xyz.reshape(-1,3))
    allp=np.concatenate(corners);vert,idx=np.unique(allp,axis=0,return_inverse=True)
    q=idx.reshape(-1,4);tri=np.concatenate([q[:,[0,1,2]],q[:,[0,2,3]]])
    return vert.astype(float),tri

def glb(path,xyz,tri):
    # GLTF Y-up conversion; preserve right-handed orientation.
    xyz=xyz[:,[0,2,1]].copy();xyz[:,2]*=-1
    a=np.asarray(xyz,dtype='<f4');b=np.asarray(tri,dtype='<u4');raw=a.tobytes()+b.tobytes()
    doc={'asset':{'version':'2.0','generator':'Silver Reign STEP2'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],'meshes':[{'primitives':[{'attributes':{'POSITION':0},'indices':1}]}],'buffers':[{'byteLength':len(raw)}],'bufferViews':[{'buffer':0,'byteOffset':0,'byteLength':a.nbytes,'target':34962},{'buffer':0,'byteOffset':a.nbytes,'byteLength':b.nbytes,'target':34963}],'accessors':[{'bufferView':0,'componentType':5126,'count':len(a),'type':'VEC3','min':a.min(0).tolist(),'max':a.max(0).tolist()},{'bufferView':1,'componentType':5125,'count':b.size,'type':'SCALAR','min':[int(b.min())],'max':[int(b.max())]}]}
    j=json.dumps(doc,separators=(',',':')).encode();j+=b' '*(-len(j)%4)
    path.write_bytes(struct.pack('<4sII',b'glTF',2,12+8+len(j)+8+len(raw))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(raw),b'BIN\0')+raw)

def deform(vertices,source,target,max_displacement=.25):
    """Common master RBF warp with explicitly matched 3D control points."""
    vertices,source,target=map(lambda x:np.asarray(x,float),(vertices,source,target))
    if source.shape!=target.shape or source.ndim!=2 or source.shape[1]!=3 or len(source)<4 or np.linalg.matrix_rank(source-source.mean(0))<3:raise ValueError('need >=4 noncoplanar control points')
    if not all(np.isfinite(x).all() for x in (vertices,source,target)):raise ValueError('nonfinite controls')
    if np.linalg.norm(target-source,axis=1).max()>max_displacement:raise ValueError('excessive control displacement')
    warp=RBFInterpolator(source,target-source,kernel='thin_plate_spline',smoothing=0)
    delta=warp(vertices)
    if np.linalg.norm(delta,axis=1).max()>max_displacement:raise ValueError('excessive extrapolation')
    return vertices+delta

def join_anchors(vertices,indices,targets,max_gap=.05):
    """Translate independent mesh to align matched anchors; reject large gap or residual."""
    vertices=np.asarray(vertices,float);targets=np.asarray(targets,float)
    anchors=vertices[np.asarray(indices,int)];delta=(targets-anchors).mean(0)
    before=float(np.linalg.norm(targets-anchors,axis=1).max())
    if before>max_gap:raise ValueError('anchor gap beyond limit')
    after=float(np.linalg.norm(targets-anchors-delta,axis=1).max())
    if after>before or after>1e-4:raise ValueError('anchor mismatch: requires nonrigid controls')
    return vertices+delta,{'before':before,'after':after}

def analyze(paths,out,size=96,height=None,palette=None,category='unknown',part_masks=None):
    start=time.perf_counter();out=Path(out);out.mkdir(parents=True,exist_ok=True)
    if not 32<=size<=192 or height is not None and (not math.isfinite(height) or height<=0):raise ValueError('invalid grid or height')
    masks=[];colors=[];metadata={};inputs=[];ratios=[];appearance=palette is None
    if part_masks and (not palette or set(part_masks)!=set(VIEWS)):raise ValueError('annotated masks require all four views and a palette')
    for i,name in enumerate(VIEWS):
        p=Path(paths[name]);im=read_image(p);m,method=foreground(im)
        yy,xx=np.where(m);ratios.append((xx.max()-xx.min()+1)/(yy.max()-yy.min()+1));inputs.append((p,im,m,method))
    target_h=max(4,min(size-4,int((size-4)/max(1,max(ratios)))))
    for i,(name,(p,im,m,method)) in enumerate(zip(VIEWS,inputs)):
        if part_masks:
            annotated=read_image(part_masks[name]);
            if annotated.shape!=im.shape:raise ValueError("part mask dimensions must match reference")
            _,c,_=normalize(annotated,m,size,i>=2,target_h);m,_,box=normalize(im,m,size,i>=2,target_h)
        else:m,c,box=normalize(im,m,size,i>=2,target_h)
        masks.append(m);colors.append(c);metadata[name]={'native_px':list(im.shape[:2][::-1]),'source_sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'bbox_px':box,'method':method}
    v,before,after,hist=reconstruct(masks)
    if appearance:
        # Deterministic shared color clusters across the four views; NOT semantic recognition.
        from scipy.cluster.vq import kmeans2
        samples=np.concatenate([c[m] for c,m in zip(colors,masks)]).astype(float)
        samples=samples[::max(1,len(samples)//12000)]
        unique=np.unique(samples,axis=0)
        k=min(8,len(unique))
        centers,_=kmeans2(samples,k,minit='++',seed=0,iter=20)
        palette={f'appearance_{i:02d}':p for i,p in enumerate(sorted(centers.tolist()))}
    labels=[];names=list(palette or {})
    for m,c in zip(masks,colors):labels.append(region_labels(c,m,palette or {},500 if appearance else 48)[0])
    parts=[]
    if names:
        winner,parts=match_parts(v,labels,names);np.save(out/'visible_part_labels.npy',winner)
    xyz,tri=surface(v);scale=(height or 1)/target_h;xyz=(xyz-np.array([size/2,size/2,size-(size-target_h)//2-target_h]))*scale
    glb(out/'candidate.glb',xyz,tri)
    for i,name in enumerate(VIEWS):
        pred=proj(v)[i];ref=masks[i];error=np.zeros((*ref.shape,3),np.uint8);error[ref&pred]=[70,160,100];error[ref&~pred]=[230,65,65];error[pred&~ref]=[65,110,240]
        Image.fromarray(error).save(out/(name+'_error.png'))
        # Depth from hull boundary only, not observed true depth.
        axis=1 if i%2==0 else 2
        q=np.flip(v,axis=axis) if i>=2 else v
        dep=np.where(q.any(axis),q.argmax(axis),-1)
        np.save(out/(name+'_depth.npy'),dep)
    # Discrete curvature proxy: Laplacian of smoothed occupancy on boundary.
    smooth=ndi.gaussian_filter(v.astype(np.float32),1);curv=ndi.laplace(smooth)
    np.savez_compressed(out/'volume.npz',occupancy=v,curvature_proxy=curv)
    report={'status':'candidate_only','category':category,'metadata':metadata,'grid':size,'normalized_height_voxels':target_h,'unit':'m' if height else 'normalized_height','initial_iou':dict(zip(VIEWS,before)),'final_iou':dict(zip(VIEWS,after)),'opposite_iou':{'front_back':iou(masks[0],masks[2]),'right_left':iou(masks[1],masks[3])},'iterations':hist,'vertices':len(xyz),'triangles':len(tri),'parts':parts,'semantic_status':'unsupervised_appearance_only' if appearance else ('annotated_palette_candidates' if part_masks else 'rgb_palette_candidates'),'palette':palette,'elapsed_s':round(time.perf_counter()-start,3),'warnings':['visual hull is not true depth; concavities and occlusion remain unknown','orthographic orientation and crop-centered alignment assumed','voxel surface is not animation topology','not approved; no automatic master registration']}
    (out/'report.json').write_text(json.dumps(report,indent=2));return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('manifest',type=Path);p.add_argument('output',type=Path);p.add_argument('--size',type=int,default=96);a=p.parse_args()
    cfg=json.loads(a.manifest.read_text());paths={k:a.manifest.parent/v for k,v in cfg['views'].items()}
    report=analyze(paths,a.output,a.size,cfg.get('height_m'),cfg.get('palette'),cfg.get('category','unknown'),{k:a.manifest.parent/v for k,v in cfg['part_masks'].items()} if 'part_masks' in cfg else None);print(json.dumps({k:report[k] for k in ('status','final_iou','triangles','elapsed_s')}))
