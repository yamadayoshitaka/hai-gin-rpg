"""Per-slot hair appearance/geometry overrides, independent of hairstyle presets.

Example:
python3 hair_customization.py --preset long --overrides '{"fringe_center":{"length":0.18,"color":"#b87333"},"face_framing_long.L":{"length":0.43,"color":"#141414"}}'
This creates validated per-part instructions; Blender geometry and materials must consume the result separately.
"""
import argparse
import json
import re
from hair_parts import slots, PRESETS, validate

RANGES={
 "length":(0.0,1.5), "width":(0.001,0.35), "thickness":(0.0005,0.10),
 "density":(0.0,1.0), "root_angle":(-180.0,180.0),
 "sweep":(-180.0,180.0), "curl":(0.0,1.0), "wave":(0.0,1.0),
 "taper":(0.0,1.0), "strand_count":(0,1000),
 "parting_offset":(-1.0,1.0), "volume":(0.0,3.0),
 "roughness":(0.0,1.0)
}
DEFAULTS={
 "length":0.15,"width":0.06,"thickness":0.012,"density":0.7,
 "root_angle":0.0,"sweep":0.0,"curl":0.0,"wave":0.0,
 "taper":0.6,"strand_count":12,"parting_offset":0.0,
 "volume":1.0,"color":"#35281f","roughness":0.65
}
HEX=re.compile(r"^#[0-9a-fA-F]{6}$")
def normalize(part, values):
    result=DEFAULTS.copy()
    allowed=set(part.controls)
    for key,value in values.items():
        if key not in allowed:
            raise ValueError("unsupported parameter %s on %s"%(key,part.id))
        if key=="color":
            if not isinstance(value,str) or not HEX.fullmatch(value):
                raise ValueError("color must be #RRGGBB")
            result[key]=value.lower()
        elif key in RANGES:
            low,high=RANGES[key]
            if isinstance(value,bool) or not isinstance(value,(int,float)) or not low<=value<=high:
                raise ValueError("%s outside [%s,%s]"%(key,low,high))
            if key=="strand_count" and not isinstance(value,int):
                raise ValueError("strand_count must be integer")
            result[key]=value
        else:
            # Additional slot-specific controls will require an explicit typed schema.
            raise ValueError("slot-specific control not yet supported: "+key)
    return result
def compile_style(preset,overrides=None):
    validate()
    if preset not in PRESETS:raise ValueError("unknown preset: "+preset)
    overrides=overrides or {}
    available={p.id:p for p in slots()}
    unknown=set(overrides)-set(available)
    if unknown:raise ValueError("unknown hair slots: "+",".join(sorted(unknown)))
    active=set(PRESETS[preset])|set(overrides)
    if preset=="bald" and overrides:raise ValueError("bald preset cannot have active hair")
    return {"schema_version":1,"preset":preset,"units":{"length":"meters","angles":"degrees","color":"sRGB hex"},
            "slots":{name:normalize(available[name],overrides.get(name,{})) for name in sorted(active)},
            "approved":False,"geometry_generated":False}
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--preset",choices=sorted(PRESETS),default="long")
    parser.add_argument("--overrides",default="{}")
    parser.add_argument("--out")
    a=parser.parse_args()
    obj=compile_style(a.preset,json.loads(a.overrides))
    data=json.dumps(obj,ensure_ascii=False,indent=2)
    if a.out:
        with open(a.out,"w",encoding="utf-8") as f:f.write(data+"\n")
    else:print(data)
if __name__=="__main__":main()
