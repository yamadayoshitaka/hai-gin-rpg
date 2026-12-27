"""Explicit landmark-triangle photo-to-UV bake (no guessed UV mapping).

Correspondences are [image_x,image_y,u,v] normalized to [0,1].
A calibrated face UV correspondence file is REQUIRED; a portrait alone is
insufficient to infer anatomical UV positions. Uncovered atlas stays unchanged.
"""
import argparse,json
from pathlib import Path
import numpy as np
from PIL import Image

def bake(photo,base,correspondences,triangles,out,size=2048):
    if not (256<=size<=4096):raise ValueError("atlas size out of range")
    src=np.asarray(Image.open(photo).convert("RGB"),dtype=np.uint8)
    atlas=np.asarray(Image.open(base).convert("RGB").resize((size,size)),dtype=np.uint8).copy()
    pts=np.asarray(correspondences,dtype=float)
    raw_tris=np.asarray(triangles)
    if raw_tris.ndim!=2 or raw_tris.shape[1]!=3 or raw_tris.dtype.kind not in "iu":
        raise ValueError("Triangle indices must be exact integers")
    tris=raw_tris.astype(np.int64)
    if pts.ndim!=2 or pts.shape[1]!=4 or len(pts)<3 or not np.isfinite(pts).all() or np.any((pts<0)|(pts>1)):
        raise ValueError("Expected finite normalized image/UV correspondences")
    if tris.ndim!=2 or tris.shape[1]!=3 or len(tris)==0 or np.any(tris<0) or np.any(tris>=len(pts)):
        raise ValueError("Invalid correspondence triangle indices")
    h,w=src.shape[:2]
    coverage=np.zeros((size,size),dtype=np.uint8)
    for tri in tris:
        v=pts[tri]
        # UV v points upward, while atlas raster y points downward.
        dst=np.column_stack((v[:,2]*size,(1-v[:,3])*size))
        source=np.column_stack((v[:,0]*(w-1),v[:,1]*(h-1)))
        matrix=np.column_stack((dst,np.ones(3)))
        if abs(np.linalg.det(matrix))<1e-5:raise ValueError("Degenerate UV triangle")
        x0=max(0,int(np.floor(dst[:,0].min())));x1=min(size,int(np.ceil(dst[:,0].max())))
        y0=max(0,int(np.floor(dst[:,1].min())));y1=min(size,int(np.ceil(dst[:,1].max())))
        if x1<=x0 or y1<=y0:continue
        yy,xx=np.mgrid[y0:y1,x0:x1]
        pixels=np.stack((xx+.5,yy+.5,np.ones_like(xx)),axis=-1)
        bary=pixels@np.linalg.inv(matrix)
        inside=np.all(bary>=-1e-6,axis=-1)
        if not inside.any():continue
        # Reject overlapping UV triangles rather than silently painting one
        # photographic feature over another anatomical island.
        if np.any(coverage[y0:y1,x0:x1][inside]):
            raise ValueError('Overlapping UV triangles in photo mapping')
        uvxy=bary@source
        sx=np.clip(np.rint(uvxy[...,0]).astype(int),0,w-1)
        sy=np.clip(np.rint(uvxy[...,1]).astype(int),0,h-1)
        patch=atlas[y0:y1,x0:x1];patch[inside]=src[sy[inside],sx[inside]]
        coverage[y0:y1,x0:x1][inside]=255
    if not coverage.any():raise ValueError("No covered atlas pixels")
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    Image.fromarray(atlas).save(out/"skin_albedo.png")
    Image.fromarray(coverage).save(out/"skin_photo_coverage.png")
    report={"coverage_fraction":float((coverage>0).mean()),"triangle_count":len(tris),
            "approved":False,"method":"Explicit UV correspondences; nearest-pixel triangle bake",
            "limitations":["Unmapped UV retains base atlas","No occlusion or view-angle correction","Requires manually verified camera-to-UV correspondences"]}
    (out/"skin_photo_bake_report.json").write_text(json.dumps(report,indent=2))
    return report

def main():
    ap=argparse.ArgumentParser()
    for k in ("photo","base","mapping","out"):ap.add_argument("--"+k,required=True)
    ap.add_argument("--size",type=int,default=2048)
    a=ap.parse_args();mapping=json.loads(Path(a.mapping).read_text())
    print(json.dumps(bake(a.photo,a.base,mapping["correspondences"],mapping["triangles"],a.out,a.size)))

if __name__=="__main__":main()
