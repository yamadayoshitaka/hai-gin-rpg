"""Validate semantic candidate without treating estimates as measurements."""
import json, math
from pathlib import Path
from jsonschema import Draft202012Validator

def run(data):
    schema=json.loads(Path(__file__).with_name("semantic.schema.json").read_text())
    Draft202012Validator(schema).validate(data)
    def index(rows):
        result={}
        for row in rows:
            if row["id"] in result:
                raise ValueError("duplicate id: "+row["id"])
            result[row["id"]]=row
        return result
    parts=index(data["parts"])
    assemblies=index(data["assemblies"])
    images=set(data["sourceImageIds"])
    for part in parts.values():
        for box in part["perViewBoxes"]:
            x0,y0,x1,y1=box["boxPx"]
            if box["imageId"] not in images or x0>=x1 or y0>=y1:
                raise ValueError("invalid semantic box: "+part["id"])
        for point in part["landmarks"]:
            if point["imageId"] not in images or not all(map(math.isfinite,point["pointPx"])):
                raise ValueError("invalid landmark")
        if "estimatedSizeM" in part and not all(math.isfinite(x) and x>0 for x in part["estimatedSizeM"]):
            raise ValueError("invalid estimated size")
    visited=set()
    active=set()
    def visit(aid):
        if aid in active: raise ValueError("assembly cycle: "+aid)
        if aid in visited: return
        active.add(aid)
        ids=set()
        for child in assemblies[aid]["children"]:
            iid=child["instanceId"]
            if iid in ids: raise ValueError("duplicate instance: "+iid)
            ids.add(iid)
            for key in ("position","rotation","scale"):
                if not all(map(math.isfinite,child[key])): raise ValueError("invalid transform")
            if not all(x>0 for x in child["scale"]): raise ValueError("invalid scale")
            ref=child["refId"]
            if child["kind"]=="PART":
                if ref not in parts: raise ValueError("missing part: "+ref)
            else:
                if ref not in assemblies: raise ValueError("missing assembly: "+ref)
                visit(ref)
        active.remove(aid)
        visited.add(aid)
    for aid in assemblies: visit(aid)
    blockers=[x for x in data["missingInformation"] if x["severity"]=="blocking"]
    return {"status":"candidate","objectId":data["objectId"],"integrityReady":True,
            "partCount":len(parts),"assemblyCount":len(assemblies),
            "blockingInformation":blockers,"measurementReady":False,"review_required":True}
