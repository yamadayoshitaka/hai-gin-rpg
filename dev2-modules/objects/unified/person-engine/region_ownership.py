"""Assign one owner per source vertex; retain all original memberships."""
import json
import argparse
from pathlib import Path

PRIORITY=("eyelids","lips","nose","eyebrows","ears","eyes","head")
def ownership(parts):
    membership={}
    for region,record in parts["faceRegions"].items():
        for vertex in record["sourceVertexIds"]:
            if type(vertex) is not int or vertex<0:
                raise ValueError("invalid source vertex")
            membership.setdefault(vertex,set()).add(region)
    rank={r:i for i,r in enumerate(PRIORITY)}
    owners={}
    for vertex,regions in membership.items():
        owner=min(regions,key=lambda r:(rank.get(r,len(rank)),r))
        owners.setdefault(owner,[]).append(vertex)
    return {"owners":{k:sorted(v) for k,v in owners.items()},"shared":{str(k):sorted(v) for k,v in membership.items() if len(v)>1},"uniqueVertexCount":len(membership),"reviewRequired":True,"priority":list(PRIORITY)}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("parts")
    p.add_argument("output")
    a=p.parse_args()
    result=ownership(json.loads(Path(a.parts).read_text()))
    assert sum(map(len,result["owners"].values()))==result["uniqueVertexCount"]
    Path(a.output).write_text(json.dumps(result,indent=2))
