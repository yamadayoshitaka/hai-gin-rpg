"""Convert registered original image regions into fresh measurement inputs."""
from pathlib import Path
import numpy as np
from PIL import Image
from masks import process
from calibration import calibrate
from parts import REQUIRED

def load_views(cells,out):
    result=[]
    for c in cells:
        if not c.get("direction") or "origin_px" not in c or "pixels_per_unit" not in c:
            continue
        rgb=np.asarray(Image.open(c["processed_file"]).convert("RGB"))
        mask,audit=process(rgb,Path(out)/c["id"])
        projection,direction=calibrate(c["direction"],c["origin_px"],c["pixels_per_unit"])
        result.append(dict(c,rgb=rgb,mask=mask,projection=projection,camera_direction=direction))
    return result

def measured_bounds(views,margin=.001):
    # Intersect projected bounding rectangles as linear inequalities.
    from scipy.optimize import linprog
    rows=[]; limits=[]
    for v in views:
        y,x=np.nonzero(v["mask"])
        if not len(x):
            raise ValueError("Empty part mask")
        p=v["projection"]
        for i,values in enumerate((x,y)):
            rows.extend((p[i,:3],-p[i,:3]))
            limits.extend((float(values.max())-p[i,3],p[i,3]-float(values.min())))
    bounds=[]
    for axis in np.eye(3):
        low=linprog(axis,A_ub=rows,b_ub=limits,bounds=[(None,None)]*3,method="highs")
        high=linprog(-axis,A_ub=rows,b_ub=limits,bounds=[(None,None)]*3,method="highs")
        if not low.success or not high.success:
            raise ValueError("Inconsistent or unbounded multiview measurements")
        bounds.append((float(low.fun)-margin,float(-high.fun)+margin))
    return bounds

def anatomy(views):
    result={}
    textures={}
    for name in REQUIRED:
        selected=[v for v in views if v.get("part")==name]
        if len(selected)<2:
            raise ValueError("Missing isolated original views for "+name)
        result[name]={"views":selected,"bounds":measured_bounds(selected)}
        textures[name]=[dict(v,direction=v["camera_direction"]) for v in selected]
    return result,textures
