"""CPU foreground extraction and silhouette measurements; no category templates."""
import argparse
import json
from pathlib import Path
import cv2
import numpy as np

def region_candidates(image, mask):
    """Color-based region proposals, not semantic labels."""
    lab=cv2.cvtColor(image[:,:,:3],cv2.COLOR_BGR2LAB)
    quant=(lab.astype(np.int32)//32)
    codes=quant[:,:,0]*64+quant[:,:,1]*8+quant[:,:,2]
    regions=[]
    minimum=max(16,int(mask.sum()*0.005))
    for code in np.unique(codes[mask>0]):
        n,_,stats,_=cv2.connectedComponentsWithStats(((codes==code)&(mask>0)).astype(np.uint8))
        for x,y,w,h,area in stats[1:]:
            if area>=minimum:
                regions.append({"bboxPx":[int(x),int(y),int(w),int(h)],"areaPx":int(area),"colorBin":int(code),"semanticLabel":None})
    return sorted(regions,key=lambda r:-r["areaPx"])[:128]

def analyze(folder):
    folder = Path(folder)
    image = cv2.imread(str(folder / "reference.png"), cv2.IMREAD_UNCHANGED)
    if image is None or image.ndim != 3 or image.shape[2] != 4:
        raise ValueError("Expected normalized RGBA reference")
    h, w = image.shape[:2]
    if min(h, w) < 16:
        raise ValueError("Reference too small")
    if np.any(image[:,:,3] < 128):
        mask = (image[:,:,3] >= 128).astype(np.uint8)
        method = "input-alpha"
    else:
        labels = np.zeros((h,w), np.uint8)
        margin = max(1, min(h,w)//50)
        cv2.grabCut(image[:,:,:3].copy(), labels, (margin,margin,w-2*margin,h-2*margin), np.zeros((1,65),np.float64), np.zeros((1,65),np.float64), 5, cv2.GC_INIT_WITH_RECT)
        mask = np.isin(labels,[cv2.GC_FGD,cv2.GC_PR_FGD]).astype(np.uint8)
        method = "grabcut"
    points = cv2.findNonZero(mask)
    if points is None:
        raise ValueError("No foreground detected")
    x,y,bw,bh = cv2.boundingRect(points)
    contours,_ = cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)
    result = {"method":method,"bboxPx":[x,y,bw,bh],"widthHeightRatio":bw/bh,"foregroundFraction":float(mask.mean()),"absoluteScaleKnown":False,"semanticPartsKnown":False,"reviewRequired":True,"contours":[c.reshape(-1,2).tolist() for c in contours]}
    result["regionCandidates"] = region_candidates(image, mask)
    gray=cv2.cvtColor(image[:,:,:3],cv2.COLOR_BGR2GRAY)
    edges=cv2.Canny(cv2.GaussianBlur(gray,(3,3),0),50,150)
    interior=cv2.erode(mask,np.ones((3,3),np.uint8))
    edges[interior==0]=0
    if not cv2.imwrite(str(folder/"internal-edges.png"),edges):
        raise IOError("Cannot save internal edges")
    result["internalEdgePixels"]=int(np.count_nonzero(edges))
    split_mask=mask.copy()
    split_mask[cv2.dilate(edges,np.ones((3,3),np.uint8))>0]=0
    result["edgeRegionCandidates"]=region_candidates(image,split_mask)

    image[:,:,3] = mask*255
    if not cv2.imwrite(str(folder/"foreground.png"),image):
        raise IOError("Cannot save foreground")
    (folder/"analysis.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
    return result

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder")
    args = parser.parse_args()
    analyze(args.folder)
