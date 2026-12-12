"""Measured layout contract; does not invent room dimensions."""
import json,argparse
from pathlib import Path
from math import isfinite
PATTERNS=json.loads(Path(__file__).with_name("building-patterns.json").read_text())["patterns"]
def validate(spec):
    family=PATTERNS[spec["family"]]
    if spec["exterior"] not in family["exterior"] or spec["interior"] not in family["interior"]: raise ValueError("Unknown pattern")
    w,d=spec["footprint"]
    if not all(isinstance(v,int) and v>0 for v in (w,d)): raise ValueError("Invalid footprint")
    floors=set(); rooms=set(); exterior=set(); interior=set()
    for floor in spec["floors"]:
        level=floor["level"]
        if level in floors: raise ValueError("Duplicate floor")
        floors.add(level); occupied=set()
        if not floor["rooms"]: raise ValueError("Empty floor")
        for room in floor["rooms"]:
            key=(level,room["id"])
            if key in rooms: raise ValueError("Duplicate room")
            rooms.add(key)
            x,z,rw,rd=room["rect"]
            if not all(isinstance(v,int) for v in (x,z,rw,rd)) or min(rw,rd)<1 or min(x,z)<0 or x+rw>w or z+rd>d: raise ValueError("Room outside footprint")
            cells={(i,j) for i in range(x,x+rw) for j in range(z,z+rd)}
            if occupied&cells: raise ValueError("Overlapping rooms")
            occupied|=cells
        for opening in floor.get("exterior_openings",[]):
            side,offset,width,height=opening["side"],opening["offset"],opening["width"],opening["height"]
            if side not in ("north","south","east","west"): raise ValueError("Invalid side")
            limit=w if side in ("north","south") else d
            if not all(isfinite(v) for v in (offset,width,height)) or offset<0 or min(width,height)<=0 or offset+width>limit: raise ValueError("Invalid opening")
            exterior.add((level,side,offset,width,height))
        for opening in floor.get("interior_boundary_openings",[]):
            interior.add((level,opening["side"],opening["offset"],opening["width"],opening["height"]))
    if not floors or exterior!=interior: raise ValueError("Exterior/interior opening mismatch")
    if not exterior: raise ValueError("No exterior openings")
    return {"status":"layout_validated_only","floors":len(floors),"rooms":len(rooms),"openings":len(exterior)}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("layout",type=Path);a=p.parse_args();print(json.dumps(validate(json.loads(a.layout.read_text())),indent=2))
