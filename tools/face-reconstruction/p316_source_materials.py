"""P316 source-derived material separation. No generative image model.
Only observed pixels are used for pigmentation; missing skin is estimated.
"""
from PIL import Image,ImageDraw
import numpy as np
from scipy import ndimage as ndi
import math
EYES=[[33,246,161,160,159,158,157,173,133,155,154,153,145,144,163,7],[362,398,384,385,386,387,388,466,263,249,390,373,374,380,381,382]]
BROWS=[[70,63,105,66,107,55,65,52,53,46],[336,296,334,293,300,276,283,282,295,285]]
LIPS=[61,185,40,39,37,0,267,269,270,409,291,375,321,405,314,17,84,181,91,146]
def polygon(size,p,ids):
    im=Image.new("L",size);ImageDraw.Draw(im).polygon([tuple(p[i,:2]) for i in ids],fill=255);return np.asarray(im)>0
def materials(source,p,oval,out,profile):
    a=np.asarray(source.convert("RGB"),float)/255
    face=polygon(source.size,p,oval)
    eye=np.logical_or.reduce([polygon(source.size,p,i) for i in EYES])
    brow=np.logical_or.reduce([polygon(source.size,p,i) for i in BROWS])
    lip=polygon(source.size,p,LIPS)
    facew=ndi.distance_transform_edt(face)
    fwidth=max(float(np.ptp(p[oval,0])),1)
    # Remove eye imagery from the head and lid atlas; the eye geometry owns it.
    hair=np.zeros(face.shape,bool)
    if profile and profile.is_file():
        import json
        h=json.loads(profile.read_text());im=Image.new("L",source.size);d=ImageDraw.Draw(im)
        for poly in h.get("face_hair_masks",[]):d.polygon([tuple(q) for q in poly],fill=255)
        hair=np.asarray(im)>0
    eye_d=ndi.binary_dilation(eye,iterations=max(2,round(fwidth*.018)))
    hair=ndi.binary_dilation(hair,iterations=2)
    lum=a.mean(2);chroma=a[:,:,0]-a[:,:,2]
    good=face&(facew>fwidth*.025)&(~eye_d)&(~brow)&(~lip)&(~hair)&(lum>.48)&(chroma>.005)&(chroma<.27)
    if good.sum()<100:raise ValueError("insufficient observed skin samples")
    base=np.median(a[good],axis=0)
    # Keep smooth source pigmentation only, avoiding source-painted cast
    # shadows, nostril contours, hair and silhouette-edge background.
    sig=max(2.,fwidth*.035);den=ndi.gaussian_filter(good.astype(float),sig)
    local=np.stack([ndi.gaussian_filter(a[:,:,j]*good,sig)/np.maximum(den,1e-7) for j in range(3)],2)
    conf=np.clip(den/.25,0,1)*np.clip(facew/(fwidth*.10),0,1)
    local=np.clip(local,base-.09,base+.055)
    skin=base+(local-base)*conf[:,:,None]*.85
    # Preserve actual brow and lip pigmentation; blend edges. Lip and brow
    # are intentionally not duplicated as projected eye imagery.
    for mask,weight in [(brow,.95),(lip,.90)]:
        m=ndi.gaussian_filter(mask.astype(float),.8)*weight
        skin=skin*(1-m[:,:,None])+a*m[:,:,None]
    # Keep source-supported nose, philtrum and cheek detail, not just a median swatch.
    # Mask out eye apertures, hair and the silhouette; use a bounded high-pass residual.
    detailmask=face&(~eye_d)&(~hair)&(~brow)&(~lip)&(facew>fwidth*.035)
    sig2=max(2.,fwidth*.018);smooth=np.stack([ndi.gaussian_filter(a[:,:,j],sig2) for j in range(3)],2)
    residual=np.clip(a-smooth,-.115,.085)
    weight=ndi.gaussian_filter(detailmask.astype(float),1.4)*.80
    skin+=residual*weight[:,:,None]
    skin=np.clip(skin,0,1)
    path=out/"source_material_separated.png";Image.fromarray(np.uint8(skin*255)).save(path)
    lid=np.broadcast_to(base,a.shape).copy();lid=base+(local-base)*conf[:,:,None]*.4
    lpath=out/"source_lid_skin_only.png";Image.fromarray(np.uint8(np.clip(lid,0,1)*255)).save(lpath)
    return path,lpath,{"observed_skin_pixels":int(good.sum()),"removed_eye_pixels":int(eye_d.sum()),"hair_mask_pixels":int(hair.sum()),"skin_base_srgb":base.tolist(),"observed_detail_preserved":True,"detail_pixels":int(detailmask.sum()),"missing_regions":"estimated local skin color; no independent views"}
def iris(source,p,centerid,ids,out,label):
    a=np.asarray(source.convert("RGB"),float)/255;cp=p[centerid,:2]
    rad=max(2,float(np.median(np.linalg.norm(p[ids,:2]-cp,axis=1))))
    y,x=np.indices(a.shape[:2]);r=np.hypot(x-cp[0],y-cp[1])/rad
    samples=a[(r>.40)&(r<.78)]
    # Exclude white sclera and near-black pupil, estimate iris pigmentation.
    sel=samples[(samples.mean(1)>.09)&(samples.mean(1)<.64)]
    base=np.median(sel if len(sel) else samples,axis=0) if len(samples) else np.array([.30,.33,.34])
    yy,xx=np.indices((256,256));dx=(xx-127.5)/127.5;dy=(yy-127.5)/127.5
    rr=np.hypot(dx,dy);th=np.arctan2(dy,dx)
    f=.88+.14*np.sin(th*57+rr*12)+.08*np.sin(th*93-rr*18)+.06*np.cos(th*133+rr*31)
    rim=1-.65*np.clip((rr-.81)/.19,0,1)
    col=np.clip(base[None,None,:]*f[:,:,None]*rim[:,:,None],0,1)
    col[rr<.25]=.015
    path=out/("iris_"+label+"_pigment.png");Image.fromarray(np.uint8(col*255)).save(path)
    return path,{"observed_samples":int(len(sel)),"source_radius_px":rad,"iris_pigment_srgb":base.tolist(),"radial_detail_inferred":True}
