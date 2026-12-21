"""Measure silhouette extents and disconnected component candidates."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np

def measure(root, height_m=None, allowed_views=None):
    root = Path(root)
    if height_m is not None and (not np.isfinite(height_m) or height_m <= 0):
        raise ValueError("Invalid reference height")
    views = {}
    for name in ("front","right","back","left"):
        if allowed_views is not None and name not in allowed_views:
            continue
        path = root/name/"foreground.png"
        if not path.exists():
            continue
        image = cv2.imread(str(path),cv2.IMREAD_UNCHANGED)
        if image is None or image.ndim != 3 or image.shape[2] != 4:
            raise ValueError(f"Invalid foreground: {name}")
        mask = (image[:,:,3]>=128).astype(np.uint8)
        points = cv2.findNonZero(mask)
        if points is None:
            raise ValueError(f"Empty foreground: {name}")
        x,y,w,h = cv2.boundingRect(points)
        count,labels,stats,centers = cv2.connectedComponentsWithStats(mask)
        parts = []
        for i in range(1,count):
            px,py,pw,ph,area = map(int,stats[i])
            parts.append({"id":f"{name}-{i}","bboxRelative":[(px-x)/h,(py-y)/h,pw/h,ph/h],"areaPx":area,"semanticLabel":None})
        analysis_path=root/name/"analysis.json"
        regions=[]
        if analysis_path.exists():
            analysis=json.loads(analysis_path.read_text())
            for method in ("regionCandidates","edgeRegionCandidates"):
                for i,region in enumerate(analysis.get(method,[])):
                    px,py,pw,ph=region["bboxPx"]
                    regions.append({"id":f"{name}-{method}-{i}","bboxRelative":[(px-x)/h,(py-y)/h,pw/h,ph/h],"areaPx":region["areaPx"],"method":method,"semanticLabel":None})
        views[name] = {"widthHeightRatio":w/h,"widthM":None if height_m is None else w/h*height_m,"componentCandidates":parts,"regionCandidates":regions}
    if not views:
        raise ValueError("No analyzed directional references")
    result = {"schemaVersion":1,"views":views,"heightM":height_m,"absoluteScaleKnown":height_m is not None,"widthM":views.get("front",{}).get("widthM"),"depthM":views.get("right",{}).get("widthM"),"assumptions":["upright orthographic views","same full object height in each view"],"semanticPartsKnown":False,"reviewRequired":True}
    (root/"measurements.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result


def measure_classified(folder, output, height_m=None):
    """Connect uniquely labeled orthographic panels to existing measurement."""
    from prepare_reference import prepare
    from analyze_reference import analyze
    folder, output = Path(folder), Path(output)
    output.mkdir(parents=True, exist_ok=True)
    report = json.loads((folder/"classified-panels.json").read_text())
    selected, unresolved = {}, []
    for view in ("front","right","back","left"):
        candidates = [p for p in report["panels"] if p.get("view")==view and not p.get("documentRoles")]
        if len(candidates)!=1:
            unresolved.append(view)
            continue
        panel = candidates[0]
        prepare(folder/panel["file"], output/view)
        analyze(output/view)
        selected[view] = panel["file"]
    if not selected:
        raise ValueError("No uniquely labeled orthographic panels")
    result = measure(output, height_m, allowed_views=set(selected))
    result["sourcePanels"] = selected
    result["unresolvedViews"] = unresolved
    result["registrationReady"] = False
    (output/"measurements.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result


def fuse_dimensions(measurements, evidence, object_scope, tolerance=0.10):
    """Compare whole-object OCR dimensions against silhouette ratios."""
    aliases = {"全高":"height","全幅":"width","奥行":"depth"}
    values = {axis:set() for axis in aliases.values()}
    for d in evidence.get("dimensions", []):
        axis = aliases.get(d.get("normalizedLabel"))
        if d.get("objectScope")==object_scope and axis:
            value = float(d["meters"])
            if np.isfinite(value) and value>0:
                values[axis].add(round(value,6))
    candidates = {k:sorted(v) for k,v in values.items()}
    height = candidates["height"][0] if len(candidates["height"])==1 else None
    comparisons = []
    for view, data in measurements["views"].items():
        axis = "width" if view in ("front","back") else "depth"
        estimate = data["widthHeightRatio"]*height if height else None
        for target in candidates[axis]:
            error = abs(estimate-target)/target if estimate is not None else None
            comparisons.append({"view":view,"axis":axis,"imageEstimateM":estimate,"ocrM":target,"relativeError":error,"withinTolerance":None if error is None else error<=tolerance})
    return {"objectScope":object_scope,"ocrCandidatesM":candidates,"heightCandidateM":height,"comparisons":comparisons,"conflicts":[c for c in evidence.get("conflicts",[]) if c.get("objectScope")==object_scope],"tolerance":tolerance,"reviewRequired":True,"registrationReady":False}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("--height-m",type=float)
    p.add_argument("--classified-folder")
    a = p.parse_args()
    if a.classified_folder:
        measure_classified(a.classified_folder,a.root,a.height_m)
    else:
        measure(a.root,a.height_m)
