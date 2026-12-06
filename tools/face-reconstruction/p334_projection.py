"""P334 V2: sample source pixels at dense atlas texel surface coordinates, not interpolated vertex colors."""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from PIL import Image
from p334_texture import uv_coords
from p334_resolution import enhance
def build_texture(v,normals,refs,path,budget,highres=None,prefix="",size=4096,objects=None):
    if not objects:raise ValueError("triangle projection needs actual Blender meshes")
    from p334_triangle_atlas import raster,source_depth,interpolate_rows
    W=H=int(size)
    xyz,norm,tree,tri_index,bary,overlap=raster(objects,prefix,W,budget)
    raster_fraction=float((tri_index>=0).mean())
    prepared=[]
    for c in refs:
        budget();m=c["mask"];h,w=m.shape
        x=c["cx"]+c["ppu"]*(v@c["right"]);y=c["top"]+c["ppu"]*(2-v[:,2])-.5
        xx=np.rint(x).astype(int);yy=np.rint(y).astype(int);inside=(xx>=0)&(xx<w)&(yy>=0)&(yy<h)
        zb=source_depth(tree,c)
        edge=ndi.distance_transform_edt(m)
        safe=ndi.binary_erosion(m,iterations=1)
        if not safe.any():safe=m
        near=ndi.distance_transform_edt(~safe,return_distances=False,return_indices=True)
        color=c["texture_im"][near[0],near[1]]
        # Preserve native raw geometry and resample corrected/masked colors at working resolution.
        q=highres/(prefix+c["name"]+".png") if highres else None
        if highres is not None:
            if q is None or not q.is_file():raise FileNotFoundError("missing 4K working view "+str(q))
            with Image.open(q) as im:
                if max(im.size)<4096:raise ValueError("working image below 4K "+str(q))
                color=np.asarray(im.convert("RGB")).copy()
            if prefix=="bald_":
                # Preserve conservative illumination normalization from source correction;
                # restore its low frequency gain on the 4K source rather than discarding it.
                raw=np.maximum(c["im"].astype(np.float32),12.)
                gain=np.clip(c["texture_im"].astype(np.float32)/raw,.78,1.28)
                for channel in range(3):
                    field=np.asarray(Image.fromarray(gain[:,:,channel],mode="F").resize((color.shape[1],color.shape[0]),Image.Resampling.BILINEAR))
                    color[:,:,channel]=np.uint8(np.clip(color[:,:,channel]*field,0,255))
        prepared.append((c,m,edge,zb,color,near))
    W=H=int(size);out=np.zeros((H,W,3),np.float32);support=np.zeros((H,W),bool)
    for y0 in range(0,H,16):
        budget();y1=min(H,y0+16);yy,xx=np.mgrid[y0:y1,0:W]
        pos,n,valid_uv=interpolate_rows(xyz,norm,tri_index,bary,y0,y1)
        n/=np.maximum(1e-6,np.linalg.norm(n,axis=1))[:,None]
        rgb=np.zeros_like(pos);weights=np.zeros(len(pos))
        for c,m,edge,zb,color,near in prepared:
            h,w=m.shape
            u=c["cx"]+c["ppu"]*(pos@c["right"]);vv=c["top"]+c["ppu"]*(2-pos[:,2])-.5
            i=np.rint(u).astype(int).clip(0,w-1);j=np.rint(vv).astype(int).clip(0,h-1)
            visible=valid_uv&(u>=0)&(u<w)&(vv>=0)&(vv<h)&m[j,i]&np.isfinite(zb[j,i])
            dep=pos@c["cam"];vis=np.exp(-np.maximum(0,zb[j,i]-dep)**2/.055**2)
            weight=np.maximum(0,n@c["cam"])**7*visible*vis*np.clip(edge[j,i]/4,0,1)
            if prefix=="bald_":
                # P235 documented frontal priority and normal^7 visibility weighting. Avoid double facial images.
                front_region=(abs(pos[:,0])<.34)*(pos[:,1]<-.10)*(pos[:,2]>.55)*(pos[:,2]<1.65)
                if c["name"]=="front":weight*=1+24*front_region
                elif c["name"]=="right45":weight*=.35
            elif prefix=="hair_" and c["name"]=="back":
                weight*=1+3*(pos[:,1]>.15)
            # Keep real 4K samples; clamp only unsafe edge pixels to observed interior.
            su=np.where(edge[j,i]>1,u,near[1,j,i]);sv=np.where(edge[j,i]>1,vv,near[0,j,i])
            coords=[(sv+.5)*color.shape[0]/h-.5,(su+.5)*color.shape[1]/w-.5]
            vals=np.stack([ndi.map_coordinates(color[:,:,k],coords,order=1,mode="nearest") for k in range(3)],axis=1)
            rgb+=vals*weight[:,None];weights+=weight
        ok=weights>1e-7;rgb[ok]/=weights[ok,None]
        out[y0:y1]=rgb.reshape(y1-y0,W,3);support[y0:y1]=ok.reshape(y1-y0,W)
    if not support.any():raise ValueError("no supported projected texture pixels")
    # Fill genuinely unseen texels from closest observed atlas texel, mark it as inferred.
    budget();near=ndi.distance_transform_edt(~support,return_distances=False,return_indices=True)
    for y0 in range(0,H,128):
        budget();sl=slice(y0,min(H,y0+128));missing=~support[sl]
        tile=out[sl];tile[missing]=out[near[0,sl][missing],near[1,sl][missing]]
    del near
    for k in range(8 if prefix=="bald_" else 0):
        f=.5*(1-k/8);a=out[:,k].copy();b=out[:,-1-k].copy()
        out[:,k]=a+f*(b-a);out[:,-1-k]=b+f*(a-b)
    Image.fromarray(np.uint8(np.clip(out,0,255))).save(path)
    return {"method":"actual Blender triangle barycentric UV raster and BVH source depth","triangle_count":len(xyz),"uv_raster_fraction":raster_fraction,"overlap_texel_hits":overlap,"size":[W,H],"source_supported_fraction":float(support.mean()),"source_views":len(refs),"native_detail_added":False,"unseen_texels_inferred":True}
