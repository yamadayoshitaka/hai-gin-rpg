"""Image-to-render region comparison for DEV2 mannequin QA.
Requires Pillow. Does NOT certify photorealism; quantitative diagnostics for manual review.
Inputs: RGBA reference and candidate PNGs aligned to the same camera/crop.
Optional mask PNG (white = compare). Returns region silhouette IoU and RGB MAE.
"""
import argparse,json
from PIL import Image,ImageChops
def compare(reference,candidate,mask=None):
    a=Image.open(reference).convert("RGBA");b=Image.open(candidate).convert("RGBA")
    if a.size!=b.size:raise ValueError("camera-aligned images must have identical dimensions")
    m=Image.open(mask).convert("L") if mask else None
    if m and m.size!=a.size:raise ValueError("mask dimensions mismatch")
    pa=list(a.getdata());pb=list(b.getdata());pm=list(m.getdata()) if m else [255]*len(pa)
    intersection=union=diff=channels=0
    for (ar,ag,ab,aa),(br,bg,bb,ba),weight in zip(pa,pb,pm):
        if weight<128:continue
        fa=aa>=128;fb=ba>=128
        intersection+=int(fa and fb);union+=int(fa or fb)
        if fa and fb:
            diff+=abs(ar-br)+abs(ag-bg)+abs(ab-bb);channels+=3
    if union==0:raise ValueError("empty foreground comparison")
    return {"silhouette_iou":round(intersection/union,6),
            "overlap_rgb_mae":round(diff/channels,4) if channels else None,
            "foreground_union_pixels":union,"overlap_pixels":intersection,
            "quality_approved":False}
def main():
    p=argparse.ArgumentParser()
    p.add_argument("reference");p.add_argument("candidate")
    p.add_argument("--mask");p.add_argument("--out")
    a=p.parse_args()
    result=compare(a.reference,a.candidate,a.mask)
    text=json.dumps(result,indent=2)
    if a.out:open(a.out,"w").write(text+"\n")
    else:print(text)
if __name__=="__main__":main()
