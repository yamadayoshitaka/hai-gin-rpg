"""P330 source-space correction. Retain raw native masks and photos for final evaluation."""
from pathlib import Path
import numpy as np
from scipy import ndimage as ndi
from skimage.measure import find_contours
from PIL import Image,ImageDraw,ImageOps
import json,hashlib
O=Path("work/p321")
NAMES=("front","left90","back","right90","left45","right45")
F=4
def segment(im):
    rgb=im.astype(float)
    m=(rgb[:,:,0]-rgb[:,:,2]>15)&(rgb[:,:,0]-rgb[:,:,1]>4)&(rgb[:,:,0]>83)
    m=ndi.binary_fill_holes(ndi.binary_closing(m,iterations=1))
    lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0
    if cnt.max()<m.size*.15:raise ValueError("invalid source mask")
    return lab==cnt.argmax()
def refine(m):
    p=np.pad(m,4)
    signed=ndi.distance_transform_edt(p)-ndi.distance_transform_edt(~p)
    base=ndi.zoom(signed,F,order=1,grid_mode=True,mode="grid-constant")
    raw=base>0;cur=base.copy();records=[]
    def evaluate(v):
        mask=v>0
        cs=find_contours(v,0.)
        if not cs:return 1e6,0.
        q=max(cs,key=len)
        # Curvature after arc-length resampling, avoids pixel-dependent sampling density.
        delta=np.diff(q,axis=0);arc=np.r_[0,np.cumsum(np.linalg.norm(delta,axis=1))]
        if arc[-1]<=0:return 1e6,0.
        t=np.linspace(0,arc[-1],512,endpoint=False)
        xy=np.column_stack([np.interp(t,arc,q[:,j]) for j in (0,1)])/F
        dd=np.roll(xy,1,axis=0)+np.roll(xy,-1,axis=0)-2*xy
        rough=float(np.mean(np.linalg.norm(dd,axis=1)**2))
        iou=float((raw&mask).sum()/max(1,(raw|mask).sum()))
        return rough,iou
    score,_=evaluate(cur)
    for it in range(32):
        # Bounded subpixel signed-distance relaxation. Do not erase native anatomy.
        trial=.65*cur+.35*ndi.gaussian_filter(cur,1.5)
        trial=np.clip(trial,base-1.15,base+1.15)
        rough,iou=evaluate(trial);accept=rough<=score+1e-10 and iou>=.975
        records.append({"iteration":it,"curvature":rough,"raw_iou":iou,"accepted":bool(accept)})
        if not accept:break
        cur=trial
        if abs(score-rough)<1e-8:break
        score=rough
    cs=find_contours(cur,0.);q=max(cs,key=len)
    # grid_mode maps high-resolution pixel centres back to original coordinates.
    q=(q+.5)/F-.5-4
    return q,cur,records
def main():
    out=O/"source_correction";out.mkdir(exist_ok=True)
    info={};ims={};masks={};curves={};colors={}
    for name in NAMES:
        p=O/"native"/("bald_"+name+".png");im=np.asarray(Image.open(p).convert("RGB"))
        m=segment(im);ys,xs=np.where(m);top=float(ys.min());bottom=float(ys.max());ppu=(bottom-top+1)/2
        centres=[]
        for row in range(int(top+.13*(bottom-top)),int(top+.29*(bottom-top))):
            xx=np.flatnonzero(m[row])
            if len(xx):centres.append((xx[0]+xx[-1])/2)
        cx=float(np.median(centres)) if centres else float(np.median(xs))
        q,field,steps=refine(m);curves[name]=q;ims[name]=im;masks[name]=m
        interior=ndi.binary_erosion(m,iterations=3)
        colors[name]=np.median(im[interior if interior.any() else m],axis=0)
        info[name]={"raw_sha256":hashlib.sha256(p.read_bytes()).hexdigest(),"top":top,"ppu":ppu,"cx":cx,"initial_cx":cx,"iterations":steps}
        np.save(out/(name+"_contour.npy"),q)
        Image.fromarray(m.astype(np.uint8)*255).save(out/(name+"_raw_mask.png"))
        Image.fromarray((field>0).astype(np.uint8)*255).save(out/(name+"_corrected_mask_4x.png"))
    # Opposite views should have reflected silhouettes. Refine only horizontal registration,
    # keeping source image pixels intact and bounding corrections to 3 native pixels.
    for ref,other in (("front","back"),("left90","right90")):
        def mid(n):
            q=info[n];m=masks[n];z=np.linspace(.30,1.80,96);v=[]
            for t in z:
                row=int(np.clip(round(q["top"]+q["ppu"]*(2-t)-.5),0,len(m)-1))
                xx=np.flatnonzero(m[row])
                v.append((float((xx[0]+xx[-1])/2)-q["cx"])/q["ppu"] if len(xx) else np.nan)
            return np.asarray(v)
        q=info[other];a=mid(ref);trials=[]
        for i in range(12):
            err=a+mid(other);valid=np.isfinite(err)
            if not valid.any():break
            before=float(np.mean(abs(err[valid])));old=q["cx"]
            shift=float(np.median(err[valid])*q["ppu"]*.5)
            q["cx"]=float(np.clip(old+shift,q["initial_cx"]-3,q["initial_cx"]+3))
            after=float(np.mean(abs((a+mid(other))[valid])));accept=after<=before+1e-9
            trials.append({"iteration":i,"before_world":before,"after_world":after,"accepted":bool(accept)})
            if not accept:q["cx"]=old;break
            if abs(q["cx"]-old)<.02:break
        q["alignment_iterations"]=trials
    # Only modest inter-view color normalization; never paint new observed detail.
    target=np.median(np.stack(list(colors.values())),axis=0)
    review=Image.new("RGB",(6*240,2*260),(37,37,40));draw=ImageDraw.Draw(review)
    for i,n in enumerate(NAMES):
        im=ims[n];m=masks[n];q=info[n]
        gain=np.clip(target/np.maximum(colors[n],1),.92,1.08)
        q["color_gain"]=gain.tolist()
        # Estimate low-frequency illumination in linear light, bounded to protect identity.
        sr=im.astype(float)/255
        lin=np.where(sr<=.04045,sr/12.92,((sr+.055)/1.055)**2.4)
        lum=lin@np.array([.2126,.7152,.0722]);safe=ndi.binary_erosion(m,iterations=2)
        if not safe.any():safe=m
        sigma=max(3.,min(m.shape)*.055)
        den=ndi.gaussian_filter(safe.astype(float),sigma)
        low=ndi.gaussian_filter(lum*safe,sigma)/np.maximum(den,1e-5)
        median=float(np.median(lum[safe]));factor=np.clip((median/np.maximum(low,.015))**.50,.82,1.22)
        factor=np.where(den>.15,factor,1.)
        corrected_lin=np.clip(lin*factor[:,:,None],0,1)
        corrected_srgb=np.where(corrected_lin<=.0031308,12.92*corrected_lin,1.055*corrected_lin**(1/2.4)-.055)
        corrected=np.uint8(np.clip(corrected_srgb*255*gain[None,None,:],0,255))
        q["illumination_estimate"]={"linear_factor_min":float(factor[safe].min()),"linear_factor_max":float(factor[safe].max()),"not_measured_albedo":True}
        Image.fromarray(corrected).save(out/(n+"_color.png"))
        for k,arr in enumerate((im,corrected)):
            pic=Image.fromarray(arr).resize((im.shape[1]*F,im.shape[0]*F),Image.Resampling.LANCZOS)
            if k:
                xy=[(float(x*F),float(y*F)) for y,x in curves[n]]
                ImageDraw.Draw(pic).line(xy+[xy[0]],fill=(30,255,100),width=2)
            pic=ImageOps.contain(pic,(232,232));review.paste(pic,(i*240+(240-pic.width)//2,k*260+(232-pic.height)//2))
            draw.text((i*240+5,k*260+236),n+(" corrected" if k else " raw"),fill="white")
    review.save(O/"source_correction_review.jpg",quality=94)
    (O/"source_correction.json").write_text(json.dumps({"views":info,"scale":F,"native_detail_added":False,"raw_preserved":True},indent=2))
if __name__=="__main__":main()
