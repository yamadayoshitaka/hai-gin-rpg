import hashlib,json,struct,sys
from pathlib import Path
root=Path(__file__).resolve().parent
for id in ("PERSON_RIGGED_HULL_001","BUILDING_DETAILED_001"):
 d=root/"candidates"/id;m=json.loads((d/"candidate.json").read_text());b=(d/"candidate.glb").read_bytes()
 assert hashlib.sha256(b).hexdigest()==m["glbSha256"]
 n,kind=struct.unpack("<I4s",b[12:20]);assert kind==b"JSON";g=json.loads(b[20:20+n])
 assert struct.unpack("<4sII",b[:12])==(b"glTF",2,len(b))
 assert m["approvalRequired"] and not m["publicationAllowed"]
 if id.startswith("PERSON"):
  assert len(g["skins"][0]["joints"])>=65
  assert {"stand_motion","strike_motion","walk_motion"} <= {a["name"] for a in g["animations"]}
 else:
  assert len(m["building"]["floors"])==2 and m["building"]["stairs"][0]["steps"]==20
  assert len(g.get("images",[]))==4 and g.get("animations")
 assert (d/"preview.jpg").stat().st_size>0
print("candidate GLB/hash/rig/material/approval gates verified")
