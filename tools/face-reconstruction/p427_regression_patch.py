"""P427 review-only improvements after the P426 measured geometry failure.
Keep original PNGs and all release and geometry thresholds intact."""
from pathlib import Path
import py_compile
D=Path("tools/face-reconstruction")
def replace(s,old,new):
    assert s.count(old)==1,(old[:120],s.count(old))
    return s.replace(old,new,1)
def patch_detector():
    p=D/"p392_detect_landmarks.py";s=p.read_text()
    s=replace(s,'min_detection_confidence=.35','min_detection_confidence=.25')
    s=replace(s,'        if not hits:\n            results[name]', '''        # Retry difficult true profiles using neutralized chroma, padding
        # and multiple image scales. Coordinates always map to original.
        # No mirrored or synthesized landmarks are counted as observations.
        if not hits and name in ("bald_left90","bald_right90"):
            rgb=np.asarray(im).copy()
            v=rgb.astype(np.int16)
            green=(v[:,:,1]>75)&(v[:,:,1]-np.maximum(v[:,:,0],v[:,:,2])>55)
            rgb[green]=(43,43,45)
            clean=Image.fromarray(rgb)
            for sample0 in (clean,ImageOps.autocontrast(clean,cutoff=1)):
                for edge,pad in ((640,12),(768,40),(960,80),(1152,48),(1344,100),(512,4),(896,16)):
                    scale=(edge-2*pad)/max(w,h);rw,rh=round(w*scale),round(h*scale)
                    x0=(edge-rw)//2;y0=(edge-rh)//2
                    pic=Image.new("RGB",(edge,edge),(43,43,45))
                    pic.paste(sample0.resize((rw,rh),Image.Resampling.LANCZOS),(x0,y0))
                    r=detector.process(np.asarray(pic))
                    if not r.multi_face_landmarks:continue
                    a=np.array([[(lm.x*edge-x0)*w/rw,(lm.y*edge-y0)*h/rh,lm.z*edge*w/rw] for lm in r.multi_face_landmarks[0].landmark])
                    if len(a)!=478 or not np.isfinite(a).all():continue
                    if np.ptp(a[:468,0])<w*.12 or np.ptp(a[:468,1])<h*.12:continue
                    hits.append(a)
        if not hits:
            results[name]''')
    p.write_text(s);py_compile.compile(str(p),doraise=True)
def patch_fit():
    p=D/"p392_anatomical_fit.py";s=p.read_text()
    # The existing contour fit averages a badly fitting view away.
    # Add bounded joint cross-section refinement, scoring a rasterized
    # mesh silhouette against each exact source mask in the actual camera frame.
    marker='    best_score=score(best)[0]\n    A["contour_regression"]'
    s=replace(s,marker,'''    import cv2
    from PIL import ImageDraw
    # Orthographic projection identical to final 1.24-scale render.
    # Raster proxy is independent of color and camera optimization.
    R=256
    target_rasters={}
    for n,view in views.items():
        k=1.24*view["h"]/R
        trans=(k,0,view["cx"]-k*R/2,0,k,view["top"]+view["h"]/2-k*R/2)
        target_rasters[n]=np.asarray(Image.fromarray(view["q"]["mask"].astype(np.uint8)*255).transform((R,R),Image.Transform.AFFINE,trans,Image.Resampling.NEAREST))>127
    def raster(v):
        out={}
        for n,view in views.items():
            q=project(v,view["angle"])
            pix=np.rint(np.stack((R/2+q[:,0]*R/1.24,R/2-(q[:,1]-.5)*R/1.24),axis=1)).astype(np.int32)
            mask=np.zeros((R,R),np.uint8)
            # Fill individual triangles: fillPoly over all triangles at once
            # would apply even-odd rules to overlapping projections.
            for poly in pix[tr]:cv2.fillConvexPoly(mask,poly,1)
            m=mask.astype(bool);tgt=target_rasters[n]
            out[n]=float((m&tgt).sum()/max(1,(m|tgt).sum()))
        return out
    base=best.copy();cur=base.copy();base_err=score(base)[0]
    base_r=raster(base);cur_r=base_r
    def objective(r):return .65*min(r.values())+.35*float(np.mean(list(r.values())))
    report=[];accepted_count=0
    # Use the original observed silhouettes to constrain outer vertices,
    # preserve local landmark neighborhoods and keep topology unchanged.
    for epoch in range(4):
        start=cur.copy();start_r=cur_r.copy();chosen=start.copy();chosen_r=start_r
        for power in (2,4):
            for step in (.18,.35,.55):
                v=start.copy()
                for _ in range(6):
                    move=np.zeros_like(v);weight=np.zeros(len(v))
                    for n,view in views.items():
                        lo,hi=profile(v,view);tl,th=targets[n]
                        zz=np.clip(v[:,2],zstations[0],zstations[-1])
                        l=np.interp(zz,zstations,lo);r=np.interp(zz,zstations,hi)
                        dl=np.interp(zz,zstations,tl-lo);dr=np.interp(zz,zstations,th-hi)
                        ang=math.radians(view["angle"]);axis=np.array([math.cos(ang),math.sin(ang),0])
                        frac=np.clip((v@axis-l)/np.maximum(r-l,.01),0,1)
                        wl=(1-frac)**power;wr=frac**power
                        priority=1+8*max(0,.90-start_r[n])
                        move+=priority*(wl*dl+wr*dr)[:,None]*axis
                        weight+=priority*(wl+wr)
                    u=move/np.maximum(weight,1)[:,None]
                    damp=np.clip(dist[:,0]/.05,.08,1.)
                    v+=step*(.6*u+.4*neighbor(u))*damp[:,None]
                    disp=v-base;v=base+.85*disp+.15*neighbor(disp)
                    delta=T-landmarks(v);w=np.exp(-.5*(dist/.035)**2)
                    v+=.04*np.sum(delta[near]*w[:,:,None],axis=1)/np.maximum(w.sum(axis=1),.2)[:,None]
                e,st=score(v);flips,area=distortion(v);rr=raster(v)
                ok=bool(flips<.01 and area<1.3 and st<.65 and e<=max(base_err*1.15,.012) and all(rr[n]>=base_r[n]-.005 for n in rr) and objective(rr)>objective(chosen_r)+.0001)
                report.append({"epoch":epoch,"step":step,"power":power,"raster_iou":rr,"landmark_error":e,"normal_flip_fraction":flips,"area_log_strain":area,"strain":st,"accepted":ok})
                if ok:chosen=v.copy();chosen_r=rr;accepted_count+=1
        cur=chosen;cur_r=chosen_r
        if min(cur_r.values())>=.90 or objective(cur_r)<=objective(start_r)+.0001:break
    best=cur
    A["p427_raster_regression"]={"baseline":base_r,"selected":cur_r,"accepted_count":accepted_count,"trials":report,"proxy_only":True,"actual_blender_gate_unchanged":True}
    best_score=score(best)[0]
    A["contour_regression"]''')
    p.write_text(s);py_compile.compile(str(p),doraise=True)
if __name__=="__main__":
    patch_detector();patch_fit()
    print("P427 profile detection retry and worst-view raster contour regression installed; original 90% gate retained")
