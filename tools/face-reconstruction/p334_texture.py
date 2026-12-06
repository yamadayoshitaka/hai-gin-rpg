"""Continuous UV texture from measured source colors, with visibility/confidence weighting."""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image
def uv_coords(v):
    return np.c_[np.arctan2(v[:,0],-v[:,1])/(2*np.pi)+.5,np.clip(v[:,2]/2.05,.001,.999)]
def build_texture(v,normals,refs,path,budget):
    uv=uv_coords(v);rgb=np.zeros((len(v),3));weights=np.zeros(len(v))
    for c in refs:
        budget();m=c["mask"];h,w=m.shape
        x=c["cx"]+c["ppu"]*(v@c["right"]);y=c["top"]+c["ppu"]*(2-v[:,2])-.5
        xx=np.clip(np.rint(x).astype(int),0,w-1);yy=np.clip(np.rint(y).astype(int),0,h-1)
        inside=(x>=0)&(x<w)&(y>=0)&(y<h)
        depth=v@c["cam"];zb=np.full((h,w),-np.inf)
        np.maximum.at(zb,(yy[inside],xx[inside]),depth[inside])
        zb=ndi.maximum_filter(zb,size=3)
        # Prefer visible surface and interior source pixels; avoid switching at face boundaries.
        vis=np.exp(-np.maximum(0,zb[yy,xx]-depth)**2/.045**2)
        edge=ndi.distance_transform_edt(m);confidence=np.clip((edge[yy,xx]-1)/3,0,1)
        angle=np.maximum(0,normals@c["cam"])**3
        wt=(angle+.00001)*vis*confidence*inside*m[yy,xx]
        if c["name"]=="front":wt*=1+3*(v[:,1]<-.08)*(np.abs(v[:,0])<.28)
        safe=ndi.binary_erosion(m,iterations=2)
        if not safe.any():safe=m
        near=ndi.distance_transform_edt(~safe,return_distances=False,return_indices=True)
        colors=c["texture_im"][near[0],near[1]]
        vals=np.stack([ndi.map_coordinates(colors[:,:,j].astype(float),[y,x],order=1,mode="nearest") for j in range(3)],axis=1)
        rgb+=vals*wt[:,None];weights+=wt
    good=weights>1e-8
    if not good.any():raise ValueError("no valid texture source samples")
    rgb[good]/=weights[good,None]
    if (~good).any():rgb[~good]=rgb[good][cKDTree(v[good]).query(v[~good])[1]]
    # Periodic UV sampling avoids the back seam. Inverse distance interpolation of four neighbours.
    p=uv.copy();p[:,0]*=2
    coords=np.concatenate([p,p+[-2,0],p+[2,0]])
    tree=cKDTree(coords);vals=np.tile(rgb,(3,1))
    W,H=2048,2048;out=np.zeros((H,W,3),np.float32)
    for y0 in range(0,H,32):
        budget();y1=min(H,y0+32);yy,xx=np.mgrid[y0:y1,0:W]
        q=np.c_[2*(xx.ravel()+.5)/W,1-(yy.ravel()+.5)/H]
        dist,idx=tree.query(q,k=4,workers=2);wt=1/np.maximum(dist,.0003)**2
        out[y0:y1]=((vals[idx]*wt[:,:,None]).sum(axis=1)/wt.sum(axis=1)[:,None]).reshape(y1-y0,W,3)
    # Small periodic refinement limited to seam columns; preserve other facial details.
    steps=[]
    for it in range(12):
        budget();before=float(np.mean(abs(out[:,0]-out[:,-1])))
        if before<.25:break
        for k in range(4):
            f=.35*(1-k/4);a=out[:,k].copy();b=out[:,-1-k].copy()
            out[:,k]=a+f*(b-a);out[:,-1-k]=b+f*(a-b)
        steps.append({"iteration":it,"seam_before":before,"seam_after":float(np.mean(abs(out[:,0]-out[:,-1])))})
    Image.fromarray(np.uint8(np.clip(out,0,255))).save(path)
    return {"method":"continuous periodic cylindrical UV, source visibility and normal blending","size":[W,H],"source_supported_vertices":int(good.sum()),"total_vertices":len(v),"seam_iterations":steps,"native_detail_added":False}
