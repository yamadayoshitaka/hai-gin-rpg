"""P455 local contour mesh reconstruction using P454 rendered error fields."""
import bpy,cv2
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import Delaunay,cKDTree
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def clean_sources(sources,A):
    out={};report={}
    for n,(v,d,m,rgb,pol) in sources.items():
        raw=np.asarray(v["rgb"],float)/255.
        green=(raw[:,:,1]-np.maximum(raw[:,:,0],raw[:,:,2]))>.055
        mask=m&~green
        lab,k=ndi.label(mask,structure=np.ones((3,3),int));removed=0
        for i,sl in enumerate(ndi.find_objects(lab),1):
            if sl is None:continue
            y,x=sl;hh=y.stop-y.start;ww=x.stop-x.start;area=int((lab[sl]==i).sum())
            if (hh<=2 and ww>7*hh) or (area<8 and max(hh,ww)<5):
                mask[sl]&=lab[sl]!=i;removed+=area
        out[n]=(v,d,mask,rgb,pol)
        report[n]={"raw_green_removed":int((m&green).sum()),"line_speck_pixels":removed}
    A["p455_intake_cleanup"]=report
    return out

def free_mesh(scene,parts,records,sources,smooth,me,tree,H,z0,mid,coords,sample,feedback,config,rgbmat):
    # Rebuild tessellation after BMesh edits and validate explicit integer
    # indices before passing them to Blender's C-level BVH constructor.
    me.validate(verbose=True,clean_customdata=False)
    me.update(calc_edges=True)
    me.calc_loop_triangles()
    vv=np.array([tuple(v.co) for v in me.vertices],dtype=float)
    tri=np.array([tuple(int(i) for i in t.vertices) for t in me.loop_triangles],dtype=np.int64).reshape(-1,3)
    valid=np.all((tri>=0)&(tri<len(vv)),axis=1)
    valid &= (tri[:,0]!=tri[:,1])&(tri[:,1]!=tri[:,2])&(tri[:,2]!=tri[:,0])
    rejected=int((~valid).sum());tri=tri[valid]
    assert len(tri)>0,"No valid triangles in reconstructed shell"
    # Blender's Python C API may not convert numpy scalar indices reliably.
    # tolist() produces genuine Python ints rather than np.int64 objects.
    hull=BVHTree.FromPolygons([Vector(v) for v in vv.tolist()],tri.tolist(),all_triangles=True)
    print("P456_BVH_VALIDATED",len(vv),len(tri),"invalid triangles excluded",rejected,flush=True)
    report=[];materials={}
    for n in ("front","left90","right90","back"):
        v,d,m,rgb,pol=sources[n];x,y=coords(v,vv,False)
        xy=np.rint(np.column_stack((x,y))).astype(np.int32)
        cover=np.zeros(m.shape,np.uint8)
        for t in xy[tri]:cv2.fillConvexPoly(cover,t,1)
        uncovered=m&~ndi.binary_dilation(cover.astype(bool),iterations=1)
        if n in feedback:uncovered|=m&(feedback[n]["missing"]>.55)&~ndi.binary_erosion(cover.astype(bool),iterations=2)
        lab,k=ndi.label(uncovered,structure=np.ones((3,3),int))
        step=max(2,round(v["h"]*.0045*H));ax=int(np.argmax(abs(d)))
        perpendicular=("front","back") if ax==0 else ("left90","right90")
        for j,sl in enumerate(ndi.find_objects(lab),1):
            if sl is None:continue
            yy,xx=sl;component=lab[sl]==j;hh,ww=component.shape;area=int(component.sum())
            if area<12 or max(hh,ww)<max(5,int(v["h"]*.018*H)):continue
            if hh<=max(2,step) and ww>5*hh:continue
            if ww>v["h"]*config.get("strip_width",.20)*H:continue
            cm=np.zeros_like(m);cm[sl]=component
            cm=ndi.binary_dilation(cm,iterations=step)&m
            rows,cols=np.where(cm)
            contours,_=cv2.findContours(np.uint8(cm),cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
            pts=[]
            for c in contours:pts.extend(c[:,0,:][::max(1,step//2)].tolist())
            take=(rows%step==0)&(cols%step==0)
            pts.extend(np.column_stack((cols[take],rows[take])).tolist())
            P=np.unique(np.asarray(pts,float),axis=0)
            if len(P)<4:continue
            try:F=Delaunay(P).simplices
            except Exception:continue
            # Reject triangles crossing holes, background, face opening or
            # separate strands, even if their endpoints are foreground.
            Q=P[F];checks=np.concatenate((Q.mean(axis=1)[:,None,:],(Q+np.roll(Q,1,axis=1))/2),axis=1)
            good=np.all(ndi.map_coordinates(cm.astype(float),[checks[:,:,1],checks[:,:,0]],order=1,mode="constant",cval=0)>.65,axis=1)
            good &= np.max(np.linalg.norm(Q-np.roll(Q,1,axis=1),axis=2),axis=1)<step*3.2
            F=F[good]
            if len(F)<4:continue
            # Infer continuous depth with perpendicular silhouette support.
            # Unlike prior implementation, do not push unsupported sheets
            # out over nose, cheeks or neck to escape collisions.
            z=1-(P[:,1]-v["top"])/v["h"]
            q=(P[:,0]-v["cx"])[:,None]/v["h"]*v["axis"]+np.column_stack((np.zeros(len(P)),np.zeros(len(P)),z))
            depth=np.zeros(len(P));valid=np.ones(len(P),bool);attached=np.zeros(len(P),bool)
            for i,p in enumerate(q):
                origin=Vector(p+2*H*d);direction=Vector(-d)
                hit,no,_,_=hull.ray_cast(origin,direction,4*H)
                skinhit,_,_,_=tree.ray_cast(origin,direction,4*H)
                candidates=[]
                for sn in perpendicular:
                    sv,sd,sm,_,_=sources[sn];row=round(sv["top"]+(1-p[2])*sv["h"])
                    if 0<=row<sm.shape[0]:
                        u=np.flatnonzero(sm[row])
                        if len(u):candidates.extend(((u-sv["cx"])/sv["h"]*sv["axis"][ax]).tolist())
                if hit is not None:
                    depth[i]=hit[ax]+d[ax]*.0018*H;attached[i]=True
                elif candidates:
                    c=np.array(candidates);depth[i]=np.quantile(c,.76 if d[ax]>0 else .24)
                else:valid[i]=False;depth[i]=mid[ax]
                if skinhit is not None and d[ax]*(depth[i]-skinhit[ax])<.0015*H:
                    # Reject rather than forcibly moving the face-crossing
                    # artifact onto the visible skin.
                    valid[i]=False
            if not valid.any():continue
            kd=cKDTree(P);dist,idx=kd.query(P,k=min(7,len(P)))
            w=np.exp(-np.square(dist/max(1.,step*2)))*valid[idx]
            avg=np.sum(w*depth[idx],axis=1)/np.maximum(w.sum(axis=1),1e-8)
            depth=np.where(attached,depth,np.where(w.sum(axis=1)>0,avg,depth));q[:,ax]=depth
            # Face-level error support from original source and perpendicular
            # views. Extra heat-map pixels can veto unsupported components.
            center=q[F].mean(axis=1);votes=np.zeros(len(F))
            for sn in perpendicular:
                sv,sd,sm,_,sp=sources[sn]
                votes+=sample(sv,ndi.binary_dilation(sm,iterations=2),center,sp)>.35
            edge=np.max(np.linalg.norm(q[F]-q[np.roll(F,1,axis=1)],axis=2),axis=1)
            good=valid[F].all(axis=1)&(edge<.045*H)&((votes>0)|attached[F].any(axis=1))
            if n in feedback:
                x,y=coords(v,center,False)
                ex=ndi.map_coordinates(feedback[n]["extra"],[y,x],order=1,mode="constant",cval=0)
                good&=ex<.5
            F=F[good]
            if len(F)<4:continue
            used,inv=np.unique(F,return_inverse=True);F=inv.reshape(-1,3);q=q[used];P=P[used]
            normals=np.cross(q[F[:,1]]-q[F[:,0]],q[F[:,2]]-q[F[:,0]])
            rev=normals@d<0;F[rev]=F[rev][:,::-1]
            name="P455_free_"+n+"_"+str(j)
            fm=bpy.data.meshes.new(name);fm.from_pydata(q.tolist(),[],F.tolist());fm.update()
            ob=bpy.data.objects.new(name,fm);scene.collection.objects.link(ob)
            uv=fm.uv_layers.new(name="Source constrained UV")
            for f in fm.polygons:
                f.use_smooth=True
                for li in f.loop_indices:
                    a,b=P[fm.loops[li].vertex_index];uv.data[li].uv=((a+.5)/m.shape[1],1-(b+.5)/m.shape[0])
            if n not in materials:materials[n]=rgbmat("p455_free_"+n,rgb,m)
            fm.materials.append(materials[n])
            sol=ob.modifiers.new("Thin independent lock","SOLIDIFY");sol.thickness=.0012*H;sol.offset=0
            parts.append(ob);records.append({"object":name,"source":n,"region":"source_constrained_mesh","faces":len(F),"uv_preserved":True})
            report.append({"source":n,"faces":len(F),"attached_vertices":int(attached[used].sum()),"rejected_triangles":int((~good).sum())})
    return report
