"""P232 candidate visual-hull reconstruction, no old mesh input.
Six generated views are estimated observations, not measured geometry.
Produces initial geometry only; never marks complete/approved.
"""
import argparse, json, hashlib
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
from PIL import Image, ImageDraw
ANGLES=[0,45,90,180,270,315]
GROUPS={'01_bald':(3,2),'02_hair':(3,2),'03_groom':(3,2),'04_expression':(4,3),'05_viseme':(3,2),'06_detail':(3,2)}
N=512
STEP=2.5
SCALE=.00076  # provisional physical scale, not measured

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def sheets(path):
    ret={};meta={};warnings=[]
    for name,(nc,nr) in GROUPS.items():
        choices=[q for q in [path/(name+'.webp'),path/(name+'.png')] if q.is_file()]
        if len(choices)!=1:raise ValueError('one source required: '+name)
        q=choices[0]
        with Image.open(q) as im:
            a=im.convert('RGB');w,h=a.size
            if w%nc or h%nr or w//nc!=h//nr:raise ValueError('bad sheet '+name)
            n=w//nc
            meta[name]={'size':[w,h],'cell_px':n,'sha256':sha(q),'source_format':im.format}
            if n<512:warnings.append(name+': below 512px production threshold; review only')
            ret[name]=[np.asarray(a.crop((i%nc*n,i//nc*n,(i%nc+1)*n,(i//nc+1)*n))).copy() for i in range(nc*nr)]
    return ret,meta,warnings

def mask(a):
    # Background is neutral grey; compare chroma and RGB against outer margins.
    a=a.astype(np.float32);h,w=a.shape[:2]
    outer=np.r_[a[4:12,12:w-12].reshape(-1,3),a[12:h-12,4:12].reshape(-1,3),a[12:h-12,w-12:w-4].reshape(-1,3)]
    bg=np.median(outer,axis=0)
    chroma=np.ptp(a,axis=2);dist=np.linalg.norm(a-bg,axis=2)
    m=((chroma>16)&(dist>16))|((dist>55)&(chroma>8))
    m[:3]=False;m[-3:]=False;m[:,:3]=False;m[:,-3:]=False
    m=ndi.binary_closing(m,iterations=2);m=ndi.binary_fill_holes(m)
    lab,n=ndi.label(m);c=np.bincount(lab.ravel());c[0]=0
    if not c.size or c.max()<1000:raise ValueError('empty foreground')
    # Hair accessories and thin strands can be separate small components. Retain near large component.
    primary=lab==c.argmax();m=primary|(m&(ndi.distance_transform_edt(~primary)<6))
    return m

def calibration(m,kind):
    yy,xx=np.nonzero(m);top=int(yy.min());bot=int(yy.max());
    # Crown centre, robust to the neck and shoulders; not exact camera solve.
    band=m[top+25:min(bot,top+100)]
    bx=np.where(band)[1];cx=float(np.median(bx)) if len(bx) else float(np.median(xx))
    return dict(cx=cx,top=float(top),bottom=bot,area=int(m.sum()),kind=kind)
def sdf(m):return (ndi.distance_transform_edt(m)-ndi.distance_transform_edt(~m)).astype(np.float32)

def field(masks,cals,x,y,z,kind):
    v=np.full((len(z),len(y),len(x)),1e4,np.float32)
    for a,m,c in zip(ANGLES,masks,cals):
        t=np.deg2rad(a);uu=c['cx']+np.cos(t)*x[None,:]+np.sin(t)*y[:,None]
        vv=c['top']-z[:,None,None]+(10 if kind=='hair' else 0)
        u=np.broadcast_to(uu,v.shape);w=np.broadcast_to(vv,v.shape)
        p=ndi.map_coordinates(sdf(m),[w,u],order=1,mode='constant',cval=-50,prefilter=False)
        np.minimum(v,p+2.5,out=v)
    return v

def build_surface(f,x,y,z):
    f=ndi.gaussian_filter(f,1.0);f[[0,-1],:,:]=-10;f[:,[0,-1],:]=-10;f[:,:,[0,-1]]=-10
    if f.max()<=0:raise RuntimeError('empty hull')
    v,faces,n,_=marching_cubes(f,level=0,spacing=(STEP,STEP,STEP),allow_degenerate=False)
    v=v[:,[2,1,0]]+np.array([x[0],y[0],z[0]])
    # Axis permutation reverses orientation. Compute normals from signed field (outward = -gradient).
    gy=np.gradient(f,STEP,axis=1);gx=np.gradient(f,STEP,axis=2);gz=np.gradient(f,STEP,axis=0)
    uv=[(v[:,2]-z[0])/STEP,(v[:,1]-y[0])/STEP,(v[:,0]-x[0])/STEP]
    n=-np.stack([ndi.map_coordinates(g,uv,order=1,mode='nearest') for g in (gx,gy,gz)],axis=1)
    n/=np.maximum(1e-8,np.linalg.norm(n,axis=1))[:,None]
    faces=faces.astype(np.int32)
    cross=np.cross(v[faces[:,1]]-v[faces[:,0]],v[faces[:,2]]-v[faces[:,0]])
    if (cross*n[faces].mean(1)).sum()<0:faces=faces[:,::-1].copy()
    return v,faces,n

def project_colors(v,n,imgs,masks,cals,kind):
    acc=np.zeros((len(v),3),np.float32);weight=np.zeros(len(v),np.float32)
    for a,im,m,c in zip(ANGLES,imgs,masks,cals):
        t=np.deg2rad(a);right=np.array([np.cos(t),np.sin(t),0]);cam=np.array([np.sin(t),-np.cos(t),0])
        u=v@right+c['cx'];w=c['top']-v[:,2]+(10 if kind=='hair' else 0)
        px=np.rint(u).astype(int);py=np.rint(w).astype(int);h,wi=m.shape
        valid=(px>=0)&(px<wi)&(py>=0)&(py<h)
        px=np.clip(px,0,wi-1);py=np.clip(py,0,h-1)
        depth=v@cam;zb=np.full(h*wi,-1e5,np.float32);idx=py*wi+px;np.maximum.at(zb,idx[valid],depth[valid]);zb=ndi.maximum_filter(zb.reshape(h,wi),size=5)
        margin=ndi.distance_transform_edt(m)[py,px]
        ww=np.clip(n@cam,0,1)**5 * np.clip(margin/8,0,1) * valid * (depth>=zb[py,px]-8)
        if kind=='head' and a==0:ww*=2.0
        color=np.stack([ndi.map_coordinates(im[:,:,j].astype(np.float32),[w,u],order=1,mode='nearest',prefilter=False) for j in range(3)],axis=1)
        acc+=ww[:,None]*color;weight+=ww
    good=weight>1e-6
    if not good.any():raise RuntimeError('no projected colors')
    col=np.zeros_like(acc);col[good]=acc[good]/weight[good,None]
    if (~good).any():
        from scipy.spatial import cKDTree
        col[~good]=col[good][cKDTree(v[good]).query(v[~good],k=1)[1]]
    return np.clip(col,0,255).astype(np.uint8),float(good.mean())

def save_mask_review(imgs,masks,cals,out):
    sheet=Image.new('RGB',(6*256,2*280),(40,40,40));d=ImageDraw.Draw(sheet)
    for j,(im,m,c) in enumerate(zip(imgs,masks,cals)):
        orig=Image.fromarray(im).resize((256,256));sheet.paste(orig,(j*256,24));d.text((j*256+4,4),str(ANGLES[j]),fill='white')
        a=im.copy();a[~m]=(45,45,45);im2=Image.fromarray(a).resize((256,256));sheet.paste(im2,(j*256,304));d.text((j*256+4,284),f"cx {c['cx']:.0f} top {c['top']:.0f}",fill='white')
    sheet.save(out,quality=91)

def prepare(path,out):
    out.mkdir(parents=True,exist_ok=True);r,meta,warnings=sheets(path)
    head=r['01_bald'];hair=r['03_groom'];withhair=r['02_hair']
    hm=[mask(a) for a in head];gm=[mask(a) for a in hair];wm=[mask(a) for a in withhair]
    hc=[calibration(m,'head') for m in hm];gc=[calibration(m,'hair') for m in gm];wc=[calibration(m,'with_hair') for m in wm]
    save_mask_review(head,hm,hc,out/'head_masks.jpg');save_mask_review(hair,gm,gc,out/'hair_masks.jpg')
    x=np.arange(-205,207,STEP,dtype=np.float32);y=np.arange(-185,187,STEP,dtype=np.float32);z=np.arange(-495,22,STEP,dtype=np.float32)
    h=field(hm,hc,x,y,z,'head')
    # Truncate at neck/collar transition; hair may extend farther. Cut height is derived from source height.
    cut=-float(np.median([c['bottom']-c['top'] for c in hc]))*.82
    h=np.minimum(h,(z[:,None,None]-cut))
    g=field(gm,gc,x,y,z,'hair')
    # Head exclusion: actual source-derived head volume, not reused generic scalp.
    g=np.minimum(g,-h-2.0)
    # Use front hair-included skin chroma to preserve visible face opening. This is an estimated cavity, not strand reconstruction.
    a=withhair[0].astype(np.float32);rr,gg,bb=a.transpose(2,0,1)
    skin=(rr-gg>12)&(rr-gg<58)&(gg-bb<15)&(gg-bb>-5)&(rr>135)&wm[0]
    row,col=np.indices(skin.shape);cx=wc[0]['cx'];top=wc[0]['top']
    # Face region excludes crown and most shoulder; derived relative to actual source height.
    ht=wc[0]['bottom']-top
    skin&=(np.abs(col-cx)<.24*ht)&(row>top+.29*ht)&(row<top+.82*ht)
    skin=ndi.binary_closing(skin,iterations=7);skin=ndi.binary_fill_holes(skin);skin=ndi.binary_dilation(skin,iterations=4)
    fs=sdf(skin)
    uu=np.broadcast_to(x[None,:]+cx,(len(z),len(x)));vv=np.broadcast_to((top+10-z)[:,None],uu.shape)
    face=ndi.map_coordinates(fs,[vv,uu],order=1,mode='constant',cval=-50,prefilter=False)
    # Behind the approximate eye plane is allowed; front of skin opening is removed.
    g=np.minimum(g,np.maximum(-face[:,None,:],y[None,:,None]+12))
    img=Image.fromarray(np.where(skin[:,:,None],a,[45,45,45]).astype(np.uint8));img.save(out/'hair_face_opening.jpg',quality=93)
    hv,hf,hn=build_surface(h,x,y,z);gv,gf,gn=build_surface(g,x,y,z)
    hcol,hknown=project_colors(hv,hn,head,hm,hc,'head');gcol,gknown=project_colors(gv,gn,hair,gm,gc,'hair')
    # Place neck cut at z=0 in Blender. Same transform for both objects.
    offset=np.array([0,0,-cut]);np.savez_compressed(out/'candidate_geometry.npz',head_vertices=(hv+offset)*SCALE,head_faces=hf,head_colors=hcol,hair_vertices=(gv+offset)*SCALE,hair_faces=gf,hair_colors=gcol)
    audit={'state':'INITIAL_HULL_REVIEW_ONLY','source':meta,'warnings':warnings,'source_cells':sum(len(v) for v in r.values()),'head_vertices':len(hv),'head_faces':len(hf),'hair_vertices':len(gv),'hair_faces':len(gf),'head_direct_color_fraction':hknown,'hair_direct_color_fraction':gknown,'calibration':{'head':hc,'hair':gc,'with_hair':wc},'assumed_scale_m_per_px':SCALE,'neck_cut_px':cut,'blender_executed':False,'releaseApproved':False,'limitations':['approximate crown-centred orthographic alignment','visual hull cannot recover concave anatomy','hair envelope only; no individual locks, braid or physics','source color contains lighting, not UV/PBR','no integrated anatomical parts, expression or viseme rig','identity and actual camera pose unverified']}
    (out/'geometry_audit.json').write_text(json.dumps(audit,indent=2));print(json.dumps({k:audit[k] for k in ['state','source_cells','head_vertices','head_faces','hair_vertices','hair_faces','head_direct_color_fraction','hair_direct_color_fraction','warnings']}),flush=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source',type=Path);p.add_argument('output',type=Path);a=p.parse_args();prepare(a.source,a.output)
