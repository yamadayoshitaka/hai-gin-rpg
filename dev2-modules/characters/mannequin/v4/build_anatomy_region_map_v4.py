"""Stable authoring-cage vertex membership for anatomical controls and region QA.
blender -b candidate.blend -P ... -- face_anatomy_schema.json anatomy_region_map.json
IDs refer to the Blender authoring cage, not UV-split GLB vertex IDs.
"""
import bpy,sys,json
from pathlib import Path
import numpy as np

def coords(k):
    a=np.empty(len(k.data)*3,dtype=np.float32);k.data.foreach_get("co",a);return a.reshape(-1,3)
a,b=sys.argv[sys.argv.index("--")+1:]
schema=json.loads(Path(a).read_text())
maps={};union={}
for k,s in schema["controls"].items():
    maps[k]={"region":s["region"],"nodes":{}}
    for name in s["nodes"]:
        o=bpy.data.objects[name];keys=o.data.shape_keys.key_blocks
        d=coords(keys[s["targets"][0]])-coords(keys[0])
        ids=np.flatnonzero(np.linalg.norm(d,axis=1)>1.e-7).tolist()
        if len(ids)==0:raise ValueError("empty control "+k+" "+name)
        maps[k]["nodes"][name]=ids
        union.setdefault(s["region"],{}).setdefault(name,set()).update(ids)
regions={r:{n:sorted(i) for n,i in items.items()} for r,items in union.items()}
result={"index_space":"Blender source cage, not GLB seam-split vertices","controls":maps,"regions":regions,
    "body_topology_sha256":schema["topology"]["ContinuousBody"]["topology_sha256"],
    "body_source_vertex_count":len(bpy.data.objects["ContinuousBody"].data.vertices)}
Path(b).write_text(json.dumps(result,separators=(",",":")))
print({k:{n:len(ids) for n,ids in v.items()} for k,v in regions.items()})
