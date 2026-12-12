import json
from pathlib import Path
import cv2
import numpy as np
from calibration import DIRECTIONS,calibrate

def review(cells,registration,fit,out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    records={r["id"]:r for r in registration["records"]}
    fits={r["id"]:r for r in fit.get("fits",[])}
    world=fit.get("world_anchors",{})
    missing={g:sorted(set(DIRECTIONS)-{c.get("direction") for c in cells if c["group"]==g and c.get("geometry_reference")}) for g in ("bald","hair","assy")}
    results=[]
    for c in cells:
        if not c.get("geometry_reference"): continue
        im=cv2.imread(c["processed_file"])
        if im is None: raise ValueError("Unreadable source "+c["id"])
        h,w=im.shape[:2]; s=min(1.,1200/max(h,w))
        im=cv2.resize(im,(round(w*s),round(h*s)),interpolation=cv2.INTER_AREA)
        rec=records.get(c["id"],{}); f=fits.get(c["id"],{})
        for name,xy in rec.get("anchors",{}).items():
            p=tuple(np.rint(np.array(xy)*s).astype(int))
            cv2.circle(im,p,4,(0,220,0),-1)
            if name in world and "origin" in f:
                m,_=calibrate(c["direction"],f["origin"],f["scale"])
                q=tuple(np.rint((m[:,:3]@world[name]+m[:,3])*s).astype(int))
                cv2.circle(im,q,4,(0,0,255),1); cv2.line(im,p,q,(0,180,255),1)
        status="FIT ONLY" if f.get("passed") else "UNCALIBRATED"
        cv2.putText(im,status,(10,25),cv2.FONT_HERSHEY_SIMPLEX,.7,(0,0,255),2)
        cv2.imwrite(str(out/(c["id"]+".jpg")),im)
        results.append({"id":c["id"],"status":status,"error":f.get("error")})
    report={"missing_directions":missing,"views":results,"releaseApproved":False}
    (out/"inventory.json").write_text(json.dumps(report,indent=2))
    return report
