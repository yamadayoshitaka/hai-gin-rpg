"""Source-only region mapping. Coordinates are normalized to processed cell dimensions."""
import numpy as np
import cv2
from source_measure import measured_bounds
from parts import REQUIRED
from recognition import detect_views, REGIONS

def region(view, spec):
    h,w=view["mask"].shape
    polygon=np.asarray(spec["polygon"],dtype=float)
    if polygon.ndim!=2 or polygon.shape[1]!=2 or len(polygon)<3 or not np.isfinite(polygon).all() or np.any((polygon<0)|(polygon>1)):
        raise ValueError("Invalid normalized source region")
    mask=np.zeros((h,w),np.uint8)
    cv2.fillPoly(mask,[np.rint(polygon*[w-1,h-1]).astype(np.int32)],255)
    mask=cv2.bitwise_and(mask,view["mask"])
    if not mask.any():
        raise ValueError("Empty source region")
    return dict(view,mask=mask,direction=view["camera_direction"])

def map_inputs(views, manifest):
    by_id={v["id"]:v for v in views}
    def select(spec):
        return region(by_id[spec["cell"]],spec)
    anatomy={}; textures={}; bundles={}
    for name in REQUIRED:
        selected=[select(s) for s in manifest["anatomy_regions"][name]]
        if len(selected)<2:
            raise ValueError("Insufficient anatomy views: "+name)
        anatomy[name]={"views":selected,"bounds":measured_bounds(selected)}
        textures[name]=selected
    for name,spec in manifest["hair_regions"].items():
        selected=[]
        for s in spec["views"]:
            v=select(s)
            h,w=v["mask"].shape
            for key in ("root","tip"):
                v[key]=(np.asarray(s[key])*[w-1,h-1]).tolist()
            v["reverse_edges"]=s.get("reverse_edges",False)
            selected.append(v)
        bundles[name]={"views":selected,"thickness":float(spec["thickness"])}
        textures[name]=selected
    def face_views(ids):
        chosen={by_id[i]["direction"]:by_id[i] for i in ids}
        detected,failures=detect_views(chosen)
        if len(detected)<2:
            raise ValueError("Insufficient expression observations: "+str(failures))
        return list(detected.values())
    neutral=face_views(manifest["neutral_cells"])
    expressions={name:face_views(ids) for name,ids in manifest["expression_cells"].items()}
    assy={v["direction"]:dict(v,direction=v["camera_direction"]) for v in views if v["group"]=="assy" and v.get("geometry_reference")}
    if len(assy)!=10:
        raise ValueError("Ten assembly reference directions required")
    return anatomy,bundles,textures,neutral,expressions,assy
