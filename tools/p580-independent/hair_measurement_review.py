"""Source-space measurements, independent of character and hair colour.
Coordinates are image pixels and normalized image coordinates, not physical dimensions.
Structure tensor directions are unsigned local texture orientations, not strand identities.
"""
import cv2
import numpy as np
import json
from pathlib import Path

def measure(cells,root):
    root=Path(root); out=root/"hair_measurement"; out.mkdir(exist_ok=True)
    records=[]; tiles=[]
    for c in cells:
        if c["group"]!="hair": continue
        ident=c["id"]
        im=cv2.imread(c["processed_file"])
        m=cv2.imread(str(root/"mask_review"/ident/"mask.png"),0)
        rec={"id":ident,"direction":c.get("direction"),"geometry_reference":bool(c.get("geometry_reference"))}
        records.append(rec)
        if im is None or m is None or not m.any():
            rec["status"]="missing_mask"; continue
        h,w=im.shape[:2]
        if m.shape!=(h,w): rec["status"]="mask_size_mismatch"; continue
        valid=m>0
        y,x=np.nonzero(valid); x0,x1=int(x.min()),int(x.max()); y0,y1=int(y.min()),int(y.max())
        rec.update(status="foreground_candidate",image_size=[w,h],bbox_px=[x0,y0,x1,y1],bbox_normalized=[x0/w,y0/h,x1/w,y1/h],foreground_fraction=float(valid.mean()))
        # Retain all row intervals including internal gaps; never fill holes.
        sections=[]
        for yy in np.unique(np.linspace(y0,y1,96).astype(int)):
            row=np.r_[False,valid[yy],False].astype(np.int8)
            edges=np.flatnonzero(np.diff(row))
            sections.append({"y":int(yy),"intervals":edges.reshape(-1,2).tolist()})
        rec["sections_px"]=sections
        scale=min(1.,1200/max(h,w)); sw,sh=max(1,round(w*scale)),max(1,round(h*scale))
        view=cv2.resize(im,(sw,sh),interpolation=cv2.INTER_AREA)
        mask=cv2.resize(m,(sw,sh),interpolation=cv2.INTER_NEAREST)
        contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(view,contours,-1,(0,220,0),1)
        gray=cv2.cvtColor(cv2.resize(im,(sw,sh)),cv2.COLOR_BGR2GRAY).astype(np.float32)/255
        gx=cv2.Sobel(gray,cv2.CV_32F,1,0); gy=cv2.Sobel(gray,cv2.CV_32F,0,1)
        xx=cv2.GaussianBlur(gx*gx,(0,0),4); yy=cv2.GaussianBlur(gy*gy,(0,0),4); xy=cv2.GaussianBlur(gx*gy,(0,0),4)
        coherence=np.sqrt((xx-yy)**2+4*xy**2)/(xx+yy+1e-8)
        theta=.5*np.arctan2(2*xy,xx-yy)+np.pi/2
        flow=[]; step=max(12,min(sw,sh)//20)
        for v in range(step//2,sh,step):
            for u in range(step//2,sw,step):
                if mask[v,u]==0 or coherence[v,u]<.45 or xx[v,u]+yy[v,u]<1e-5: continue
                ang=float(theta[v,u]); dx=np.cos(ang)*step*.4; dy=np.sin(ang)*step*.4
                flow.append({"xy_px":[u/scale,v/scale],"axis_rad":ang,"coherence":float(coherence[v,u])})
                cv2.line(view,(round(u-dx),round(v-dy)),(round(u+dx),round(v+dy)),(0,220,255),2)
        rec["local_unsigned_flow"]=flow
        rec["semantic_verified"]=False
        cv2.rectangle(view,(round(x0*scale),round(y0*scale)),(round(x1*scale),round(y1*scale)),(255,180,0),1)
        cv2.imwrite(str(out/(ident+".jpg")),view)
        tile=np.full((360,320,3),245,np.uint8); f=min(310/sw,310/sh); tw,th=max(1,round(sw*f)),max(1,round(sh*f))
        tile[35:35+th,(320-tw)//2:(320-tw)//2+tw]=cv2.resize(view,(tw,th))
        cv2.putText(tile,ident[:38],(5,15),cv2.FONT_HERSHEY_SIMPLEX,.42,(20,20,20),1)
        cv2.putText(tile,f"{x1-x0+1} x {y1-y0+1} px",(5,30),cv2.FONT_HERSHEY_SIMPLEX,.42,(20,20,20),1)
        tiles.append(tile)
    if not tiles: raise ValueError("No hair measurement evidence")
    while len(tiles)%4: tiles.append(np.full_like(tiles[0],245))
    cv2.imwrite(str(out/"hair_measurements.jpg"),np.vstack([np.hstack(tiles[i:i+4]) for i in range(0,len(tiles),4)]))
    result={"schema":1,"units":"processed_image_pixels","semantic_registration_verified":False,"physical_scale_verified":False,"records":records,"legend":{"green":"foreground candidate boundary","yellow":"unsigned local texture axis","blue":"bounding box"}}
    (out/"hair_measurements.json").write_text(json.dumps(result,indent=2))
    return result
