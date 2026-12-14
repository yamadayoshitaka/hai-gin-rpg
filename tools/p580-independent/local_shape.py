"""Conservative local correction of newly reconstructed geometry."""
import numpy as np
import bpy
from regression import project, compare

def inspect_mesh(obj):
    mesh=obj.data
    points=np.asarray([tuple(v.co) for v in mesh.vertices])
    neighbors=[set() for _ in points]
    for e in mesh.edges:
        a,b=e.vertices
        neighbors[a].add(b); neighbors[b].add(a)
    residual=np.zeros(len(points))
    for i,adj in enumerate(neighbors):
        if adj:
            residual[i]=np.linalg.norm(points[i]-points[list(adj)].mean(axis=0))
    return points,neighbors,residual

def correct(obj, views, protected=(), iterations=12, max_shift=.00025):
    if obj.data.shape_keys:
        raise ValueError("Local correction must precede morph generation")
    views=list(views)
    if not views or not len(obj.data.vertices):
        raise ValueError('Local correction requires geometry and source views')
    if iterations<1 or max_shift<=0:
        raise ValueError('Invalid correction budget')
    protected=set(protected)
    original=np.asarray([tuple(v.co) for v in obj.data.vertices])
    def scores():
        return [compare(project([obj],v["projection"],v["mask"].shape),v["mask"]) for v in views]
    baseline=scores()
    history=[]
    for _ in range(iterations):
        points,neighbors,residual=inspect_mesh(obj)
        cutoff=max(max_shift,float(np.percentile(residual,95)))
        candidates=[i for i,r in enumerate(residual) if r>cutoff and i not in protected and neighbors[i]]
        if not candidates:
            break
        accepted=False
        for factor in (1.,.5,.25,.125):
            for i in candidates:
                delta=(points[list(neighbors[i])].mean(axis=0)-points[i])*.25
                norm=np.linalg.norm(delta)
                target=points[i]+factor*delta*min(1.,max_shift/max(norm,1e-12))
                total=target-original[i]
                obj.data.vertices[i].co=original[i]+total*min(1.,max_shift/max(np.linalg.norm(total),1e-12))
            obj.data.update()
            bpy.context.view_layer.update()
            trial=scores()
            accepted=all(t['iou']>=b['iou'] for t,b in zip(trial,baseline))
            if accepted:
                break
        history.append({"vertices":len(candidates),"accepted":accepted,"step_factor":factor})
        if not accepted:
            for v,p in zip(obj.data.vertices,points):
                v.co=p
            obj.data.update()
            bpy.context.view_layer.update()
            break
        baseline=trial
    return {"history":history,"scores":baseline,"local_shape_verified":False}


def source_regress(obj, views, out, max_shift=.001, limit=1000, seconds=90, protected=()):
    """Bounded multi-view contour fitting, preserving topology."""
    import cv2
    from regression import regress
    views=list(views)
    if len(views)<2 or obj.data.shape_keys:
        raise ValueError("Independent source fitting requires neutral mesh and multiple views")
    original=np.asarray([tuple(v.co) for v in obj.data.vertices])
    world=np.asarray(obj.matrix_world)
    linear=world[:3,:3]
    refs={}
    for i,v in enumerate(views):
        mask=(v["mask"]>0).astype(np.uint8)
        if not mask.any():
            raise ValueError("Empty part reference")
        field=cv2.distanceTransform(1-mask,cv2.DIST_L2,5)-cv2.distanceTransform(mask,cv2.DIST_L2,5)
        gy,gx=np.gradient(field)
        refs[str(i)]=(v,field,gx,gy)
    # Global fitting against fixed reference projections before local correction.
    if not protected:
        from regression import evaluate
        from pathlib import Path
        reference={k:v[0] for k,v in refs.items()}
        baseline=evaluate([obj],reference,Path(out)/"before_global")
        center=original.mean(axis=0)
        points=original.copy()
        for step in (.12,.06,.03,.015):
            for axis in range(3):
                for sign in (-1,1):
                    for mode in ("scale","translate"):
                        trial=points.copy()
                        if mode=="scale":
                            trial[:,axis]=center[axis]+(points[:,axis]-center[axis])*(1+sign*step)
                        else:
                            trial[:,axis]+=sign*step*max(np.ptp(original[:,axis]),.001)
                        try:
                            for vert,p in zip(obj.data.vertices,trial): vert.co=p
                            obj.data.update()
                            bpy.context.view_layer.update()
                            candidate=evaluate([obj],reference)
                            if all(candidate[k]["iou"]>=baseline[k]["iou"] for k in baseline) and any(candidate[k]["iou"]>baseline[k]["iou"] for k in baseline):
                                baseline=candidate
                                points=trial.copy()
                        finally:
                            for vert,p in zip(obj.data.vertices,points): vert.co=p
                            obj.data.update()
                            bpy.context.view_layer.update()
        original=points.copy()
        evaluate([obj],reference,Path(out)/"after_global")
    def propose(objects, references, best, iteration):
        points=np.asarray([tuple(v.co) for v in obj.data.vertices])
        xyz=points@linear.T+world[:3,3]
        delta=np.zeros_like(points)
        weights=np.zeros(len(points))
        for name,(v,field,gx,gy) in refs.items():
            projection=np.asarray(v["projection"])
            jac=projection[:,:3]@linear
            uv=np.rint(xyz@projection[:,:3].T+projection[:,3]).astype(int)
            h,w=field.shape
            valid=(uv[:,0]>=0)&(uv[:,0]<w)&(uv[:,1]>=0)&(uv[:,1]<h)
            idx=np.flatnonzero(valid)
            x,y=uv[idx].T
            actual=project([obj],projection,field.shape)
            contour=cv2.morphologyEx(actual,cv2.MORPH_GRADIENT,np.ones((3,3),np.uint8))
            keep=contour[y,x]>0
            idx,x,y=idx[keep],x[keep],y[keep]
            gradient=np.column_stack((gx[y,x],gy[y,x]))
            shift=-gradient*np.clip(field[y,x],-8.,8.)[:,None]
            delta[idx]+=shift@np.linalg.pinv(jac).T
            weights[idx]+=1
        delta/=np.maximum(weights[:,None],1.)
        target=points+delta*(.5/(1+iteration%4))
        if protected:
            target[list(protected)]=original[list(protected)]
        offset=target-original
        lengths=np.linalg.norm(offset,axis=1)
        target=original+offset*np.minimum(1.,max_shift/np.maximum(lengths,1e-12))[:,None]
        for vert,point in zip(obj.data.vertices,target):
            vert.co=point
        obj.data.update()
    return regress([obj],{k:v[0] for k,v in refs.items()},propose,out,limit=limit,seconds=seconds)
