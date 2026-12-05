"""P332 sampled continuous radial surface from actual Blender hull, not a donor head."""
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from mathutils import Vector

def reconstruct(v,tree,landmarks,residual,budget):
    nz,na=176,240
    bottom=float(v[:,2].min());top=float(v[:,2].max())
    z=np.linspace(bottom+.005,top-.009,nz)
    th=np.arange(na)*2*np.pi/na
    dirs=np.c_[np.sin(th),-np.cos(th)]
    # Smooth slice centres, with observed geometry as the only initial shape.
    cx=[];cy=[]
    for zz in z:
        a=v[np.abs(v[:,2]-zz)<.035]
        if len(a)<4:a=v[np.argsort(abs(v[:,2]-zz))[:32]]
        cx.append((a[:,0].min()+a[:,0].max())*.5)
        cy.append((a[:,1].min()+a[:,1].max())*.5)
    cx=ndi.gaussian_filter1d(cx,5);cy=ndi.gaussian_filter1d(cy,5)
    rad=np.full((nz,na),np.nan)
    for i,zz in enumerate(z):
        budget();centre=np.array([cx[i],cy[i],zz])
        for j,(dx,dy) in enumerate(dirs):
            r=Vector((dx,dy,0));o=Vector(centre)+r*3
            hit,_,_,dist=tree.ray_cast(o,-r,3.0)
            if hit is not None and dist<2.997:rad[i,j]=3-dist
    good=np.isfinite(rad)
    if good.mean()<.85:raise ValueError("insufficient actual surface ray samples")
    if not good.all():
        tiled=np.tile(rad,(1,3));valid=np.isfinite(tiled)
        idx=ndi.distance_transform_edt(~valid,return_distances=False,return_indices=True)
        rad=tiled[idx[0],idx[1]][:,na:2*na]
    def points(r):
        return np.stack([cx[:,None]+r*dirs[None,:,0],cy[:,None]+r*dirs[None,:,1],np.broadcast_to(z[:,None],r.shape)],axis=2)
    def rough(r):
        # Axial and angular second differences, native grid units; sensitive to terraces.
        a=np.diff(r,n=2,axis=0)
        b=np.roll(r,-1,axis=1)+np.roll(r,1,axis=1)-2*r
        return float(np.sqrt(np.mean(a*a)+np.mean(b*b)))
    init=rough(rad);base_err=residual(points(rad).reshape(-1,3),details=True)
    cur=rad.copy();steps=[]
    # Preserve broad nasal/lip features through bounded anisotropic smoothing.
    # Do not freeze entire horizontal rows, which was the previous artefact.
    zz=z[:,None];xx=points(rad)[:,:,0];front=np.maximum(0,np.cos(th))[None,:]
    protect=np.zeros_like(rad)
    for n in ("nose","lip","chin","eye_L","eye_R"):
        x0,z0=landmarks[n]
        protect=np.maximum(protect,np.exp(-((xx-x0)/.085)**2-((zz-z0)/.055)**2)*front)
    for it in range(48):
        budget()
        sm=ndi.gaussian_filter(cur,(2.3,2.0),mode=("nearest","wrap"))
        trial=cur+(.58-.28*protect)*(sm-cur)
        trial=np.maximum(.002,np.clip(trial,rad-.11,rad+.11))
        err=residual(points(trial).reshape(-1,3),details=True)
        new=rough(trial);old=rough(cur)
        # Bounded per-source drift; smooth-surface priority does not silently certify fidelity.
        accept=new<old and np.all(err<=base_err+.85)
        steps.append({"iteration":it,"roughness_before":old,"roughness_after":new,"source_error_px":err.tolist(),"accepted":bool(accept)})
        if not accept:break
        cur=trial
        if new<init*.08 or old-new<1e-7:break
    pp=points(cur).reshape(-1,3)
    # Close neck underside and crown with independent pole vertices.
    verts=np.vstack([pp,[cx[0],cy[0],bottom],[cx[-1],cy[-1],top]])
    faces=[]
    for i in range(nz-1):
        for j in range(na):
            k=i*na+j;l=i*na+(j+1)%na;faces.append((k,l,l+na,k+na))
    b=len(pp);t=b+1
    for j in range(na):
        k=(j+1)%na
        faces.append((b,k,j));faces.append((t,(nz-1)*na+j,(nz-1)*na+k))
    grid={"z":z,"cx":cx,"cy":cy,"r":cur,"top":top,"bottom":bottom}
    return verts,faces,grid,{"method":"radial rays from actual head, periodic continuous surface regridding and anisotropic fairing","sample_valid_fraction":float(good.mean()),"initial_roughness":init,"final_roughness":rough(cur),"initial_source_error_px":base_err.tolist(),"final_source_error_px":residual(pp,details=True).tolist(),"iterations":steps,"vertices":len(verts),"faces":len(faces),"inferred_cross_section":True}
def scalp_point(grid,angle,z,off=0.):
    zz=float(np.clip(z,grid["z"][0],grid["z"][-1]));rad=grid["r"];na=rad.shape[1]
    u=(angle%(2*np.pi))*na/(2*np.pi);j=int(u)%na;k=(j+1)%na;f=u-int(u)
    rr=np.interp(zz,grid["z"],rad[:,j]*(1-f)+rad[:,k]*f)
    x=np.interp(zz,grid["z"],grid["cx"]);y=np.interp(zz,grid["z"],grid["cy"])
    return np.array([x+(rr+off)*np.sin(angle),y-(rr+off)*np.cos(angle),zz])
