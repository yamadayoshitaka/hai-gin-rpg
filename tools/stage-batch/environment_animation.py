"""Review animation helpers for independent, authored mesh parts."""
import math
from building_parts import animate
from mathutils import Vector
def add_environment_clips(obj,spec):
    p=obj.location.copy();r=obj.rotation_euler.copy()
    for name in spec.get("clips",[]):
        kind=name["kind"];label=name["name"]
        if kind=="wind":
            a=math.radians(float(name.get("degrees",5)))
            poses=[(1,p,r),(20,p,(r.x+a,r.y,r.z)),(40,p,r),(60,p,(r.x-a,r.y,r.z)),(80,p,r)]
        elif kind in ("collapse","crater","deck_break","span_collapse","impact"):
            delta=Vector(name["offset"]);angle=Vector(name.get("rotation",[0,0,0]))
            poses=[(1,p,r),(int(name.get("frames",40)),p+delta,tuple(r[i]+angle[i] for i in range(3)))]
        else: raise ValueError("Unsupported motion "+kind)
        animate(obj,label,poses)
