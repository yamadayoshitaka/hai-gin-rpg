"""Source-derived expression deformation, preserving neutral mesh topology."""
import numpy as np
from recognition import triangulate

def landmarks_3d(views, indices, max_error=8):
    result={}
    for i in indices:
        observations=[(v["projection"],v["points"][i]) for v in views if i<len(v["points"])]
        point,errors=triangulate(observations,max_error)
        result[i]=point
    return result

def transfer(obj, neutral, target, indices, radius, max_shift):
    if radius<=0 or max_shift<=0:
        raise ValueError("Invalid deformation limits")
    ids=list(indices)
    if not ids or any(i not in neutral or i not in target for i in ids):
        raise ValueError("Missing expression landmarks")
    anchors=np.asarray([neutral[i] for i in ids])
    delta=np.asarray([target[i]-neutral[i] for i in ids])
    if np.max(np.linalg.norm(delta,axis=1))>max_shift:
        raise ValueError("Expression displacement exceeds measured limit")
    world=obj.matrix_world
    inverse=np.asarray(world.inverted())
    points=np.asarray([tuple(world@v.co) for v in obj.data.vertices])
    output=[]
    for p in points:
        d=np.linalg.norm(anchors-p,axis=1)
        weights=np.maximum(0,1-d/radius)**2
        shift=(weights@delta)/max(1.,weights.sum())
        q=inverse@np.append(p+shift,1.)
        output.append(q[:3].tolist())
    return output

def build_targets(objects, neutral_views, expression_views, part_indices, radius, max_shift):
    indices=sorted(set(i for ids in part_indices.values() for i in ids))
    neutral=landmarks_3d(neutral_views,indices)
    targets={}
    for name,views in expression_views.items():
        target=landmarks_3d(views,indices)
        targets[name]={part:transfer(objects[part],neutral,target,ids,radius,max_shift)
                       for part,ids in part_indices.items()}
    return targets
