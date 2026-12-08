"""P435 review-only: revert destructive fringe replacement; bounded per-part
gap repair and independent ribbon silhouette candidate with projection checks."""
from pathlib import Path
import py_compile
D=Path("tools/face-reconstruction")
p=D/"p417_groom_trial.py";s=p.read_text()
def replace(old,new):
    global s
    assert s.count(old)==1,(old[:120],s.count(old))
    s=s.replace(old,new,1)
replace('    parts=[];movable={}', '''    # Score per-part projections without erasing source-supported voxels.
    # Compare candidate occupancy in the fixed calibrated coordinate grid.
    def proj(q):return [q.any(axis=1),q.any(axis=0),q.any(axis=2)]
    def iou_pair(a,b):return float((a&b).sum()/max(1,(a|b).sum()))
    def components(q):
        _,count=ndi.label(q,structure=ndi.generate_binary_structure(3,1))
        return int(count)
    def outside_only(q,original):
        extra=np.argwhere(q&~original)
        if len(extra):
            xyz=np.column_stack((xs[extra[:,0]],ys[extra[:,1]],zs[extra[:,2]]))
            bad=np.array([signed(neutral,v)<.004 for v in xyz])
            if bad.any():q[tuple(extra[bad].T)]=False
        return q
    def repair_part(region,k):
        name=names[k];original=region.copy()
        old_count=components(original);old_proj=proj(original)
        best=original;best_count=old_count;trials=[]
        # Never remove original strands. Bridge only nearby, locally
        # supported endpoints, not all disconnected structures globally.
        for radius in (1,2,3):
            grid=np.indices((2*radius+1,)*3)-radius
            ball=(grid**2).sum(axis=0)<=radius**2
            q=original|ndi.binary_closing(original,structure=ball)
            # Closing cannot extend through another part except narrow
            # attachment transitions. Keep the original observed hull nearby.
            q=original|(q&ndi.binary_dilation(occ,iterations=1))
            q=outside_only(q,original)
            count=components(q)
            scores=[iou_pair(a,b) for a,b in zip(old_proj,proj(q))]
            growth=float((q&~original).sum()/max(1,original.sum()))
            ok=count<best_count and min(scores)>=.985 and growth<=.07
            trials.append({"radius_voxels":radius,"components":count,"projection_retention":scores,"added_fraction":growth,"accepted":bool(ok)})
            if ok:best=q;best_count=count
        A.setdefault("p435_repairs",{})[name]={"before_voxel_components":old_count,"after_voxel_components":best_count,"trials":trials,"original_voxels_preserved":bool(np.all(best[original]))}
        return best
    # The bow has its own source cell. Derive its outline from that
    # cell, register it to the blue rear bow and infer a shallow rear
    # surface from the measured existing ribbon depth. Keep old candidate
    # if the new one worsens the independently observed side/rear masks.
    def ribbon_candidate(original):
        import cv2
        detail=load("detail_ribbon")
        dm=mask(detail)
        lab,_=ndi.label(dm);sizes=np.bincount(lab.ravel());sizes[0]=0
        dm=lab==sizes.argmax()
        v=views["back"]
        rr=v["ribbon"]
        def box(m):
            y,x=np.where(m)
            assert len(x)>20
            return np.array([x.min(),y.min(),x.max(),y.max()],float)
        a=box(dm);b=box(rr)
        sx=(b[2]-b[0])/max(1,a[2]-a[0]);sy=(b[3]-b[1])/max(1,a[3]-a[1])
        mapped=cv2.warpAffine(dm.astype(np.uint8),np.array([[sx,0,b[0]-sx*a[0]],[0,sy,b[1]-sy*a[1]]]),(rr.shape[1],rr.shape[0]),flags=cv2.INTER_NEAREST)>0
        xx,zz=np.meshgrid(xs,zs,indexing="ij")
        px=v["cx"]-v["h"]*xx;py=v["top"]+(1-zz)*v["h"]
        outline=ndi.map_coordinates(mapped.astype(np.uint8),[py,px],order=0,mode="constant",cval=0)>0
        ids=np.argwhere(original)
        if len(ids)<20 or not outline.any():return original
        # Back surface follows measured posterior bow depth by height,
        # with only a bounded thickness instead of a full-depth extrusion.
        ymed=[];thick=[]
        for j in range(len(zs)):
            sample=ys[ids[abs(ids[:,2]-j)<=3,1]]
            ymed.append(float(np.median(sample)) if len(sample)>8 else np.nan)
            thick.append(float(np.quantile(sample,.80)-np.quantile(sample,.20))/2 if len(sample)>8 else np.nan)
        valid=np.isfinite(ymed)
        if valid.sum()<5:return original
        ix=np.arange(len(zs))
        mid=ndi.gaussian_filter1d(np.interp(ix,ix[valid],np.array(ymed)[valid]),2)
        width=np.clip(ndi.gaussian_filter1d(np.interp(ix,ix[valid],np.array(thick)[valid]),2),.008,.028)
        targets={}
        for n in ("back","left90","right90"):
            o=views[n]
            u=xs if n=="back" else ys
            uu,z0=np.meshgrid(u,zs,indexing="ij")
            sign=-1 if n in ("back","right90") else 1
            targets[n]=ndi.map_coordinates(o["ribbon"].astype(np.uint8),[o["top"]+(1-z0)*o["h"],o["cx"]+sign*uu*o["h"]],order=0,mode="constant",cval=0)>0
        def scores(q):
            a=q.any(axis=1);b=q.any(axis=0)
            return {n:iou_pair(a if n=="back" else b,t) for n,t in targets.items()}
        baseline=scores(original);chosen=original;best=sum(baseline.values());trials=[]
        for factor in (.7,1.,1.25):
            for shift in (-.012,0.,.012):
                q=outline[:,None,:]&(abs(Y-mid[None,None,:]-shift)<=width[None,None,:]*factor)
                q=outside_only(q.copy(),np.zeros_like(q))
                rr0=scores(q);count=components(q)
                ok=count<=components(original) and all(rr0[n]>=baseline[n]-.015 for n in baseline) and sum(rr0.values())>best+.001
                trials.append({"thickness_factor":factor,"depth_shift":shift,"components":count,"source_blue_projection_iou":rr0,"accepted":bool(ok)})
                if ok:chosen=q;best=sum(rr0.values())
        A["p435_ribbon"]={"detail_source":"detail_ribbon","baseline":baseline,"selected":scores(chosen),"selected_independent_outline":bool(chosen is not original),"depth_inferred":True,"trials":trials}
        return chosen
    parts=[];movable={}''')
replace('        # Smooth only narrow transition band; preserve fine locks.\n        field=ndi.gaussian_filter(region.astype(np.float32),.65)', '''        if k==11:region=ribbon_candidate(region)
        region=repair_part(region,k)
        # Less smoothing on thin observed locks; keep the original
        # geometry path rather than replacing it with a narrow sweep.
        field=ndi.gaussian_filter(region.astype(np.float32),.48 if k in (2,3,4,5,10,11) else .65)''')
replace('    assert len(parts)>=5,"insufficient separated groom components"', '''    assert len(parts)>=5,"insufficient separated groom components"
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    for ob in parts:
        ed=np.array([tuple(e.vertices) for e in ob.data.edges],int)
        n=len(ob.data.vertices)
        graph=coo_matrix((np.ones(len(ed)),(ed[:,0],ed[:,1])),shape=(n,n)).tocsr()
        count,labels0=connected_components(graph,directed=False)
        A["parts"][ob.name.removeprefix("Character_hair_")]["connected_components"]=int(count)
    A["p435_limitations"]=["Bounded local bridges are not proof of root attachment.","Independent ribbon candidate accepted only on measured projection improvement; depth is inferred.","Other parts retain P433 construction."]
    save()
    print("P435_PART_REPAIR="+json.dumps({"repairs":A.get("p435_repairs",{}),"ribbon":A.get("p435_ribbon",{}),"parts":A["parts"]}),flush=True)''')
p.write_text(s);py_compile.compile(str(p),doraise=True)
print("P435 bounded part repair and independent ribbon trial installed; 95% and collision gates unchanged")
