"""Source-only image part candidates. No per-character color or accessory
name required. Classical vision estimates are not certified semantics."""
import cv2,numpy as np
from scipy import ndimage as ndi
def hair_regions(rgb,valid):
    # Work at native pixel resolution; 4K interpolation does not create
    # extra information. Robust Lab dominant modes distinguish material
    # changes from ordinary brightness changes in the same hair.
    lab=cv2.cvtColor(rgb,cv2.COLOR_RGB2LAB).astype(np.float32)
    safe=ndi.binary_erosion(valid,iterations=1)
    if safe.sum()<100:safe=valid
    chroma=lab[:,:,1:];med=np.median(chroma[safe],axis=0)
    dist=np.linalg.norm(chroma-med,axis=2)
    cutoff=max(14.,float(np.percentile(dist[safe],70))+5)
    material=(dist>cutoff)&safe
    material=ndi.binary_closing(material,iterations=2)&valid
    labels,n=ndi.label(material);counts=np.bincount(labels.ravel())
    keep=counts>=max(12,int(valid.sum()*.003));keep[0]=False
    material=ndi.binary_fill_holes(keep[labels])&valid
    # Broad, coherent curved ridges are detail candidates, not a claim
    # that a braid or bun has been semantically identified.
    g=lab[:,:,0]/255.;fine=ndi.gaussian_filter(g,1.2)
    broad=ndi.gaussian_filter(g,5.)
    gx=ndi.sobel(fine,axis=1);gy=ndi.sobel(fine,axis=0)
    xx=ndi.gaussian_filter(gx*gx,3);yy=ndi.gaussian_filter(gy*gy,3);xy=ndi.gaussian_filter(gx*gy,3)
    coherence=np.sqrt((xx-yy)**2+4*xy**2)/np.maximum(xx+yy,1e-8)
    ridge=np.abs(fine-broad)
    detail=(ridge>max(.025,float(np.percentile(ridge[safe],77))))&(coherence>.45)&safe&~material
    detail=ndi.binary_dilation(detail,iterations=2)&valid&~material
    return material,detail,{"native_size":list(rgb.shape[:2][::-1]),"material_pixels":int(material.sum()),"detail_candidate_pixels":int(detail.sum()),"chroma_threshold":cutoff,"method":"adaptive Lab material + multiscale structure tensor","semantic_certified":False}
def measure_opening(rgb,seed):
    # Seed is an optional approximate landmark trace mapped into native
    # PNG coordinates. Only the actual pixels provide opening evidence.
    # Search locally: do not include the nostrils or chin shadow.
    m=np.asarray(seed,float);span=max(4.,m[1,0]-m[0,0]);cx=(m[0,0]+m[1,0])*.5
    top=min(m[2,1],m[4,1]);bottom=max(m[3,1],m[5,1])
    x0=max(0,int(cx-span*.68));x1=min(rgb.shape[1],int(cx+span*.68+1))
    y0=max(0,int(top-span*.10));y1=min(rgb.shape[0],int(bottom+span*.10+1))
    roi=rgb[y0:y1,x0:x1]
    if min(roi.shape[:2])<4:return None
    # Upsample the local ROI to 4K long edge for subpixel contour fitting,
    # but thresholds and confidence are tied to the native pixel count.
    sc=4096/max(roi.shape[:2]);sc=min(sc,32.)
    a=cv2.resize(roi,None,fx=sc,fy=sc,interpolation=cv2.INTER_CUBIC).astype(np.float32)
    h,w=a.shape[:2];Y,X=np.mgrid[:h,:w];X=X/sc+x0;Y=Y/sc+y0
    red=a[:,:,0]-(a[:,:,1]+a[:,:,2])*.5
    gray=.299*a[:,:,0]+.587*a[:,:,1]+.114*a[:,:,2]
    roi_gate=(np.abs(X-cx)<span*.57)&(Y>=top-span*.03)&(Y<=bottom+span*.03)
    # Lip chroma and luminance; dark interior is connected to the mouth
    # center, not simply any dark pixel in the bounding box.
    local=gray[roi_gate]
    if not len(local):return None
    dark=(gray<min(125.,float(np.percentile(local,36))))&(red>3)&roi_gate
    n,lab,stats,cent=cv2.connectedComponentsWithStats(dark.astype(np.uint8),8)
    mid=(m[4]+m[5])*.5
    if n<=1:return None
    score=stats[1:,cv2.CC_STAT_AREA]/(1+((cent[1:,0]/sc+x0-mid[0])/(span*.23))**2+((cent[1:,1]/sc+y0-mid[1])/(span*.13))**2)
    j=int(np.argmax(score))+1
    if stats[j,cv2.CC_STAT_AREA]/sc**2<3:return None
    mask=lab==j
    # Inner aperture includes teeth/tongue surrounded by the dark region.
    mask=ndi.binary_fill_holes(mask)
    ys,xs=np.where(mask);xx=xs/sc+x0;yy=ys/sc+y0
    # Boundary profile at central 30% is robust to tapered corners.
    central=np.abs(xx-np.median(xx))<span*.15
    if central.sum()<5:return None
    upper=float(np.percentile(yy[central],3));lower=float(np.percentile(yy[central],97))
    left=float(np.percentile(xx,2));right=float(np.percentile(xx,98))
    if lower-upper<1 or right-left<2:return None
    out=m.copy();out[4]=[(left+right)*.5,upper];out[5]=[(left+right)*.5,lower]
    # Outer lips detected independently; preserve initial corners if low
    # contrast. Do not confuse a dark inner opening with the outer lip.
    lip=(red>max(13.,float(np.percentile(red[roi_gate],65))))&roi_gate
    ly,lx=np.where(lip)
    if len(lx)>10:
        lx=lx/sc+x0;ly=ly/sc+y0;central=np.abs(lx-cx)<span*.18
        if central.sum()>10:
            out[2,1]=min(upper,float(np.percentile(ly[central],4)))
            out[3,1]=max(lower,float(np.percentile(ly[central],96)))
    # Sample the entire upper/lower inner boundary in 41 columns, in
    # units of the measured outer mouth width. Include zero-gap corners.
    ts=np.linspace(-1,1,41);profile=[];outer_profile=[]
    ly,lx=np.where(lip);lx=lx/sc+x0;ly=ly/sc+y0
    for t in ts:
        x=cx+t*span*.5
        near=np.abs(xx-x)<max(.5,span/80)
        outer_near=np.abs(lx-x)<max(.65,span/65)
        if outer_near.sum()>4:outer_profile.append([float(t),float(np.percentile(ly[outer_near],3)),float(np.percentile(ly[outer_near],97)),True])
        else:outer_profile.append([float(t),float((upper+lower)*.5),float((upper+lower)*.5),False])
        if near.sum()>3:
            profile.append([float(t),float(np.percentile(yy[near],3)),float(np.percentile(yy[near],97)),True])
        else:profile.append([float(t),float((upper+lower)*.5),float((upper+lower)*.5),False])
    return out,{"outer_lip_profile_native":outer_profile,"aperture_profile_native":profile,"native_dark_area":float(mask.sum()/sc**2),"inner_width_px":right-left,"inner_height_px":lower-upper,"native_roi":[x0,y0,x1,y1],"working_roi_size":[w,h],"method":"native seeded dark aperture + lip chroma","confidence":"candidate; teeth may split dark component"}
