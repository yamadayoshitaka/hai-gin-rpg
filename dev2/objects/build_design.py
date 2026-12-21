"""Build a generic design candidate; unresolved geometry blocks generation."""
import argparse
import json
import math
import re
from pathlib import Path


def build_part_candidates(evidence, object_scope):
    """Expand semantic quantities without inventing spatial geometry."""
    groups = {}
    for row in evidence.get("parts", []):
        if row.get("objectScope") != object_scope:
            continue
        groups.setdefault(row["label"], set()).add(int(row["quantity"]))
    parts, conflicts = [], []
    for label, counts in sorted(groups.items()):
        if len(counts)!=1 or not 0<next(iter(counts))<=10000:
            conflicts.append({"label":label,"quantityCandidates":sorted(counts)})
            continue
        for i in range(next(iter(counts))):
            parts.append({"id":f"part-{len(parts)+1:04d}","label":label,"instance":i+1,"geometry":None,"dimensionsM":None,"positionM":None,"rotationDeg":None,"connections":[],"status":"semantic_candidate","reviewRequired":True})
    return {"parts":parts,"quantityConflicts":conflicts,"generationReady":False}



def projection_bounds(observation, view_ratio):
    """Normalized upright projection bounds, centered horizontally, ground at z=0."""
    x,y,w,h = observation["bboxRelative"]
    u0,u1 = x-view_ratio/2,x+w-view_ratio/2
    z0,z1 = 1-y-h,1-y
    view = observation["view"]
    if view in ("back","left"):
        u0,u1 = -u1,-u0
    return {"axis":"x" if view in ("front","back") else "y","horizontal":[u0,u1],"vertical":[z0,z1],"units":"object_height","orientationAssumed":True}


def spatial_box_candidates(observations):
    """Intersect orthogonal projections; retain ambiguous pairs as hypotheses."""
    xs=[o for o in observations if o["projectionBounds"]["axis"]=="x"]
    ys=[o for o in observations if o["projectionBounds"]["axis"]=="y"]
    boxes=[]
    for x in xs:
        for y in ys:
            a,b=x["projectionBounds"],y["projectionBounds"]
            lo=max(a["vertical"][0],b["vertical"][0])
            hi=min(a["vertical"][1],b["vertical"][1])
            union=max(a["vertical"][1],b["vertical"][1])-min(a["vertical"][0],b["vertical"][0])
            if union<=0 or hi<=lo or (hi-lo)/union<0.5:
                continue
            bounds=[a["horizontal"],b["horizontal"],[lo,hi]]
            boxes.append({"sourceComponents":[x["componentId"],y["componentId"]],"boundsRelative":bounds,"centerRelative":[sum(v)/2 for v in bounds],"dimensionsRelative":[v[1]-v[0] for v in bounds],"verticalIoU":(hi-lo)/union,"semanticPartId":None,"reviewRequired":True})
    return boxes

def deduplicate_regions(observations, threshold=0.90):
    """Merge near-identical same-view boxes, retaining all source evidence."""
    def iou(a, b):
        x,y,w,h=a
        X,Y,W,H=b
        intersection=max(0,min(x+w,X+W)-max(x,X))*max(0,min(y+h,Y+H)-max(y,Y))
        union=w*h+W*H-intersection
        return intersection/union if union>0 else 0
    kept=[]
    for obs in observations:
        evidence={"componentId":obs["componentId"],"method":obs["regionMethod"],"bboxRelative":obs["bboxRelative"],"areaPx":obs["areaPx"]}
        match=next((k for k in kept if k["view"]==obs["view"] and all(iou(e["bboxRelative"],obs["bboxRelative"])>=threshold for e in k["regionEvidence"])),None)
        if match is None:
            kept.append(dict(obs,regionEvidence=[evidence]))
        else:
            match["regionEvidence"].append(evidence)
    return kept


def associate_part_observations(parts, measurements):
    """Preserve spatial candidates without equating disconnected pixels with semantic parts."""
    observations=[]
    for view, data in measurements.get("views", {}).items():
        for component in data.get("componentCandidates", []) + data.get("regionCandidates", []):
            observations.append({"view":view,"componentId":component["id"],"bboxRelative":component["bboxRelative"],"areaPx":component["areaPx"],"regionMethod":component.get("method","connected_component"),"semanticPartId":None,"candidatePartIds":[p["id"] for p in parts["parts"]],"matchingBasis":"unfiltered semantic inventory; no spatial identity established"})
    observations=deduplicate_regions(observations)
    for observation in observations:
        observation["projectionBounds"]=projection_bounds(observation,measurements["views"][observation["view"]]["widthHeightRatio"])
    return {"parts":parts["parts"],"observations":observations,"boxCandidates":spatial_box_candidates(observations),"associationStatus":"unresolved","generationReady":False}



def connection_candidates(boxes, tolerance=0.01):
    """Identify near-contact hypotheses in normalized object-height units."""
    connections=[]
    for i,a in enumerate(boxes):
        for j in range(i+1,len(boxes)):
            b=boxes[j]
            if set(a["sourceComponents"]) & set(b["sourceComponents"]):
                continue
            overlaps=[min(x[1],y[1])-max(x[0],y[0]) for x,y in zip(a["boundsRelative"],b["boundsRelative"])]
            for axis in range(3):
                if abs(overlaps[axis])<=tolerance and all(overlaps[k]>0 for k in range(3) if k!=axis):
                    connections.append({"boxIndices":[i,j],"contactAxis":axis,"gapRelative":max(0,-overlaps[axis]),"status":"contact_hypothesis","reviewRequired":True})
    return connections

def scale_box_candidates(spatial, fused):
    """Convert relative geometry using provisional OCR scale; never certify it."""
    height=fused.get("heightCandidateM")
    boxes=[]
    for box in spatial.get("boxCandidates", []):
        item=dict(box)
        item["centerM"]=[v*height for v in box["centerRelative"]] if height else None
        item["dimensionsM"]=[v*height for v in box["dimensionsRelative"]] if height else None
        item["scaleSource"]="provisional_ocr_height" if height else "unresolved"
        boxes.append(item)
    return {"boxCandidates":boxes,"connectionCandidates":connection_candidates(boxes),"heightCandidateM":height,"generationReady":False,"reviewRequired":True}

def build_unified_design(measurements, evidence, fused):
    """Shared evidence integration for batch and interactive generation."""
    parts = build_part_candidates(evidence, fused["objectScope"])
    spatial = associate_part_observations(parts, measurements)
    geometry = scale_box_candidates(spatial, fused)
    return {"schemaVersion": 1, "objectScope": fused["objectScope"],
            "measurements": measurements, "dimensionEvidence": fused,
            "semanticInventory": parts, "spatialEvidence": spatial,
            "geometryEvidence": geometry, "generationReady": False,
            "registrationReady": False}


def build(root, object_id, material_id):
    root = Path(root)
    if not re.fullmatch(r"[A-Za-z0-9_-]+",object_id):
        raise ValueError("Invalid object ID")
    measurements = json.loads((root/"measurements.json").read_text())
    dimensions = [measurements.get(k) for k in ("widthM","depthM","heightM")]
    issues = []
    if not all(isinstance(v,(int,float)) and math.isfinite(v) and v>0 for v in dimensions):
        issues.append("absolute_dimensions_unresolved")
    if not material_id:
        issues.append("material_unresolved")
    # Silhouette components are observations, not verified 3D parts.
    issues.append("semantic_parts_and_3d_geometry_unresolved")
    candidate = {"schemaVersion":1,"id":object_id,"material":{"id":material_id},"dimensionsM":dimensions,"parts":[],"observations":measurements["views"],"status":"analysis_candidate","generationReady":False,"blockingIssues":issues}
    (root/"design-candidate.json").write_text(json.dumps(candidate,indent=2),encoding="utf-8")
    return candidate

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("--object-id",required=True)
    p.add_argument("--material-id")
    a = p.parse_args()
    print(json.dumps(build(a.root,a.object_id,a.material_id)))
