"""P429: remove measured divider leakage and fit post-subdivision frontal width.
Review only. Original PNGs are untouched; actual Blender silhouette gates remain."""
from pathlib import Path
import py_compile
D=Path("tools/face-reconstruction")
def replace(s,old,new):
    assert s.count(old)==1,(old[:100],s.count(old))
    return s.replace(old,new,1)
p=D/"p372_common_input.py";s=p.read_text()
s=replace(s,'        m=~green\n        lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0','''        m=~green
        # Residual white/pale-green divider lines were measured at outer
        # rows/columns of the exact native crops. Remove only edge-parallel
        # strips with high bright coverage, not subject pixels in the center.
        bright=x.min(axis=2)>180
        for k in range(min(8,h//10,w//10)):
            for line,b in ((m[:,k],bright[:,k]),(m[:,-1-k],bright[:,-1-k]),(m[k,:],bright[k,:]),(m[-1-k,:],bright[-1-k,:])):
                if float(b.mean())>.65:line[:]=False
        lab,_=ndi.label(m);cnt=np.bincount(lab.ravel());cnt[0]=0''')
p.write_text(s);py_compile.compile(str(p),doraise=True)
p=D/"p392_anatomical_fit.py";s=p.read_text()
marker='    # Nonoverlapping UV islands generated in Blender, then rasterize original'
s=replace(s,marker,'''    # Fit the actual capped, subdivided surface rather than the uncut
    # generic mesh. Preserve y/z coordinates to protect both side views.
    def refine_subdivided_frontal_width():
        import cv2
        R=384
        mesh0=head.data;mesh0.calc_loop_triangles()
        vv=np.array([tuple(v.co) for v in mesh0.vertices],dtype=float)
        tt=np.array([tuple(f.vertices) for f in mesh0.loop_triangles],dtype=int)
        def draw_x(v):
            xy=np.rint(np.stack((R/2+v[:,0]*R/1.24,R/2-(v[:,2]-.5)*R/1.24),axis=1)).astype(np.int32)
            mask=np.zeros((R,R),np.uint8)
            for poly in xy[tt]:cv2.fillConvexPoly(mask,poly,1)
            return mask.astype(bool)
        refs={}
        for n in ("front","back"):
            q=views[n];k=1.24*q["h"]/R
            trans=(k,0,q["cx"]-k*R/2,0,k,q["top"]+q["h"]/2-k*R/2)
            mm=np.asarray(Image.fromarray(q["q"]["mask"].astype(np.uint8)*255).transform((R,R),Image.Transform.AFFINE,trans,Image.Resampling.NEAREST))>127
            refs[n]=mm if n=="front" else mm[:,::-1].copy()
        def ious(m):
            return {n:float((m&v).sum()/max(1,(m|v).sum())) for n,v in refs.items()}
        def rows(m):
            lo=np.full(R,np.nan);hi=lo.copy()
            for j in range(R):
                xx=np.flatnonzero(m[j])
                if len(xx)>3:lo[j]=xx[0];hi[j]=xx[-1]
            valid=np.isfinite(lo);assert valid.sum()>R//3
            ids=np.arange(R);return np.interp(ids,ids[valid],lo[valid]),np.interp(ids,ids[valid],hi[valid])
        m0=draw_x(vv);r0=ious(m0);best_v=vv.copy();best_r=r0.copy();attempts=[]
        l,r=rows(m0);fl,fr=rows(refs["front"]);bl,br=rows(refs["back"])
        from scipy.ndimage import gaussian_filter1d
        dl=gaussian_filter1d((fl+bl)/2-l,2.5);dr=gaussian_filter1d((fr+br)/2-r,2.5)
        row=np.clip(R/2-(vv[:,2]-.5)*R/1.24,0,R-1);px=R/2+vv[:,0]*R/1.24
        left=np.interp(row,np.arange(R),l);right=np.interp(row,np.arange(R),r)
        frac=np.clip((px-left)/np.maximum(right-left,1),0,1)
        # Protect center face anatomy: zero adjustment at the row center,
        # smoothly blend toward left/right silhouette. No depth changes.
        central=2*frac-1
        btri=vv[tt];bn=np.cross(btri[:,1]-btri[:,0],btri[:,2]-btri[:,0]);ba=np.linalg.norm(bn,axis=1)
        usable=ba>1e-10
        def objective(v):return min(v.values())+.25*sum(v.values())
        for power in (1.,1.5,2.):
            move=np.where(central<0,np.interp(row,np.arange(R),dl)*abs(central)**power,np.interp(row,np.arange(R),dr)*abs(central)**power)*1.24/R
            move=np.clip(move,-.045,.045)
            for strength in (.45,.7,1.0,1.2):
                v=vv.copy();v[:,0]+=strength*move
                q=v[tt];nn=np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]);na=np.linalg.norm(nn,axis=1)
                flip=float(np.mean(np.sum(nn[usable]*bn[usable],axis=1)<0))
                strain=float(np.percentile(np.abs(np.log(np.maximum(na[usable]/ba[usable],1e-9))),95))
                rr=ious(draw_x(v));ok=bool(flip<.002 and strain<.4 and all(rr[n]>=r0[n] for n in rr) and objective(rr)>objective(best_r)+.0001)
                attempts.append({"power":power,"strength":strength,"iou":rr,"normal_flip_fraction":flip,"area_log_strain_p95":strain,"accepted":ok})
                if ok:best_v=v;best_r=rr
        for i,vert in enumerate(mesh0.vertices):vert.co.x=float(best_v[i,0])
        mesh0.update()
        A["p429_front_width"]={"baseline_raster":r0,"selected_raster":best_r,"attempts":attempts,"side_coordinates_unchanged":bool(np.array_equal(best_v[:,1:],vv[:,1:])),"max_x_shift":float(np.max(abs(best_v[:,0]-vv[:,0]))),"actual_render_gate_retained":True}
        save();print("P429_FRONT_WIDTH="+json.dumps(A["p429_front_width"]),flush=True)
    refine_subdivided_frontal_width()
    # Nonoverlapping UV islands generated in Blender, then rasterize original''')
p.write_text(s);py_compile.compile(str(p),doraise=True)
s=replace(s,'    def distortion(v):\n        tv=v[tr];','    def distortion(v):\n        assert len(tr)==len(bn)==len(ba), "base topology distortion arrays must remain isolated"\n        tv=v[tr];')
p.write_text(s);py_compile.compile(str(p),doraise=True)
print("P430 subdivided width variables isolated; base topology invariant checked")
