"""P334 V2: smooth implicit multiview sculpt, not ring mesh or Boolean intersections."""
import numpy as np
from scipy import ndimage as ndi
from skimage.measure import marching_cubes
def build_head(refs,zz,base_x,landmarks,budget):
    # Fixed isotropic world grid. Signed distances are in world units, not image pixels.
    step=.014
    xs=np.arange(-1.1,1.1+step,step);ys=np.arange(-1.25,1.25+step,step);zs=np.arange(-.056,2.056+step,step)
    X,Y,Z=np.meshgrid(xs,ys,zs,indexing="ij",sparse=True)
    shape=(len(xs),len(ys),len(zs));acc=np.full(shape,-np.inf,dtype=np.float32)
    # Smooth max of view constraints; excludes front/back ear silhouettes from skull field.
    for c in refs:
        budget();m=c["mask"];h,w=m.shape
        if c["name"] in ("front","back"):
            rowz=2-(np.arange(h)-c["top"]+.5)/c["ppu"]
            lo=np.interp(rowz,zz,base_x[0]);hi=np.interp(rowz,zz,base_x[1])
            if c["name"]=="back":lo,hi=-hi,-lo
            u=(np.arange(w)-c["cx"])/c["ppu"]
            m=m&(u[None,:]>=lo[:,None])&(u[None,:]<=hi[:,None])
        d=(ndi.distance_transform_edt(~m)-ndi.distance_transform_edt(m))/c["ppu"]
        d=ndi.gaussian_filter(d,1.05)
        u=c["cx"]+c["ppu"]*(X*c["right"][0]+Y*c["right"][1])
        v=c["top"]+c["ppu"]*(2-Z)-.5
        uv=np.stack([np.broadcast_to(v,shape),np.broadcast_to(u,shape)])
        val=ndi.map_coordinates(d,uv,order=1,mode="constant",cval=.30).astype(np.float32)
        # Obliques are approximate; soften their intersection rather than allow them to slice off the head.
        if c["name"] in ("left45","right45"):val-=.065
        tau=.035
        acc=tau*np.logaddexp(acc/tau,val/tau)
    budget()
    acc=ndi.gaussian_filter(acc,1.45)
    # Close volume within valid image-derived height. Round boundary with signed distance relaxation.
    acc=np.maximum(acc,np.broadcast_to(np.maximum(-Z,Z-2.0),shape))
    acc[[0,-1],:,:]=1;acc[:,[0,-1],:]=1;acc[:,:,[0,-1]]=1
    verts,faces,_,_=marching_cubes(acc,level=0,spacing=(step,step,step),allow_degenerate=False)
    verts+=np.array([xs[0],ys[0],zs[0]])
    # Sculpt local eye sockets, brow and mouth relief only on the front.
    x,y,z=verts.T;front=np.clip((-y-.06)/.24,0,1)**2
    delta=np.zeros(len(verts))
    for n,wx,wz,d in [("eye_L",.09,.055,.060),("eye_R",.09,.055,.060),("brow_L",.11,.05,-.021),("brow_R",.11,.05,-.021),("nose",.052,.10,-.025),("lip",.115,.04,-.015),("chin",.15,.07,-.012)]:
        a,b=landmarks[n];delta+=d*np.exp(-((x-a)/wx)**2-((z-b)/wz)**2)*front
    verts[:,1]+=delta
    return verts,faces,{"grid":list(shape),"step_world":step,"source_views":len(refs),"vertex_count":len(verts),"face_count":len(faces),"ear_excluded_from_skull":True,"occluded_detail_inferred":True}
