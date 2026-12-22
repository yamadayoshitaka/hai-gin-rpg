"""Independent part-master resolution, reference and candidate gate helpers."""
from copy import deepcopy
def merge(base,patch):
    out=deepcopy(base)
    for key,value in patch.items():
        if key in out and isinstance(out[key],dict) and isinstance(value,dict):out[key]=merge(out[key],value)
        else:out[key]=deepcopy(value)
    return out
def resolve_parts(masters,instances):
    result=[];seen=set()
    for item in instances:
        if item['id'] in seen:raise ValueError('duplicate instance id')
        seen.add(item['id'])
        mid=item.get('master_id')
        if mid is not None and mid not in masters:raise ValueError('missing master '+mid)
        base=deepcopy(masters.get(mid,{}))
        base.pop('id',None)
        if 'overrides' in item and any(k in item['overrides'] for k in ('id','master_id','parent_id')):raise ValueError('identity cannot be overridden')
        instance={k:v for k,v in item.items() if k!='overrides'}
        resolved=merge(merge(base,instance),item.get('overrides',{}))
        result.append(resolved)
    ids={x['id']:x for x in result}
    for i in ids:
        path=set();j=i
        while j is not None:
            if j in path or j not in ids:raise ValueError('missing/cyclic parent')
            path.add(j);j=ids[j].get('parent_id')
    return result
def can_delete(master_id,instances):
    return not any(x.get('master_id')==master_id for x in instances)
REQUIRED_GATES=('silhouette_95','native_segmentation_verified','semantic_parts_verified','landmarks_verified','rig_and_dynamic_verified','material_and_license_verified','mobile_verified','independent_character_validated','mesh_closed')
def can_register(audit):
    return all(audit.get('gates',{}).get(k) is True for k in REQUIRED_GATES) and audit.get('auto_register') is True
