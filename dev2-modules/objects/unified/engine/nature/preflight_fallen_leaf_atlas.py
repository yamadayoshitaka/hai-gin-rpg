"""Prepare photograph-based CC0 single fallen-leaf atlas for DEV2 QA preflight ONLY.
Never generates GLB, changes registry, consumes the fifth quality revision or approves placement.
"""
import hashlib, io, json, re, time, urllib.request, urllib.error, zipfile
from pathlib import Path
from PIL import Image
import argparse

ASSET="LeafSet030"
URL="https://ambientcg.com/get?file="+ASSET+"_1K-JPG.zip"
MAX_ZIP=20_000_000
MAPS={"color":r"_Color\.(?:jpg|jpeg|png)$",
      "opacity":r"_Opacity\.(?:jpg|jpeg|png)$",
      "normal":r"_NormalGL\.(?:jpg|jpeg|png)$",
      "roughness":r"_Roughness\.(?:jpg|jpeg|png)$"}

def get_verified_archive():
    for attempt in range(1,4):
        try:
            req=urllib.request.Request(URL,headers={"User-Agent":"SILVER-REIGN-DEV2/1.0; CC0-leaf-atlas-preflight"})
            with urllib.request.urlopen(req,timeout=45) as response:
                data=response.read(MAX_ZIP+1)
            if len(data)>MAX_ZIP:raise ValueError("PHOTO_ARCHIVE_OVER_LIMIT")
            if not data.startswith(b"PK\x03\x04"):raise ValueError("PHOTO_ARCHIVE_NOT_ZIP")
            return data
        except (TimeoutError,urllib.error.URLError,ConnectionError) as e:
            if attempt==3:raise
            print("OFFICIAL_CC0_ARCHIVE_RETRY",attempt,str(e),flush=True)
            time.sleep(attempt*2)
    raise AssertionError("UNREACHABLE")

def preflight(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    data=get_verified_archive()
    archive_sha=hashlib.sha256(data).hexdigest()
    (out/"official-LeafSet030_1K-JPG.zip").write_bytes(data)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        entries=[{"name":i.filename,"bytes":i.file_size} for i in z.infolist() if not i.is_dir()]
        (out/"archive-index.json").write_text(json.dumps({"source":URL,"sha256":archive_sha,"entries":entries},indent=2)+"\n")
        photos={}
        for key,pattern in MAPS.items():
            hits=[i for i in z.infolist() if not i.is_dir() and
                  re.search(pattern,Path(i.filename).name,re.IGNORECASE) and
                  Path(i.filename).name.startswith(ASSET+"_")]
            if len(hits)!=1:
                raise ValueError("REQUIRED_REAL_PHOTO_MAP_MISSING_OR_DUPLICATE:"+key+":"+str([e["name"] for e in entries]))
            row=hits[0]
            if row.file_size<1024 or row.file_size>10_000_000:raise ValueError("INVALID_REAL_PHOTO_MAP_SIZE:"+key)
            blob=z.read(row)
            with Image.open(io.BytesIO(blob)) as im:
                im.verify()
            photos[key]={"bytes":blob,"filename":Path(row.filename).name,"sha256":hashlib.sha256(blob).hexdigest()}
            (out/(key+Path(row.filename).suffix.lower())).write_bytes(blob)
    with Image.open(io.BytesIO(photos["color"]["bytes"])) as im:color=im.convert("RGB")
    with Image.open(io.BytesIO(photos["opacity"]["bytes"])) as im:alpha=im.convert("L")
    if color.size!=alpha.size or min(color.size)<512:raise ValueError("COLOR_OPACITY_DIMENSION_MISMATCH")
    lo,hi=alpha.getextrema()
    if lo>=80 or hi<=180:raise ValueError("PHOTO_ALPHA_IS_NOT_A_TRANSPARENT_MASK")
    mask=alpha.point(lambda v:255 if v>127 else 0)
    coverage=mask.histogram()[255]/(mask.size[0]*mask.size[1])
    if not 0.025<coverage<0.95:raise ValueError("IMPLAUSIBLE_PHOTOGRAPH_ALPHA_COVERAGE:"+str(coverage))
    rgba=color.copy().convert("RGBA");rgba.putalpha(mask)
    rgba.save(out/"photographed-oak-leaves-alpha.png")
    w,h=mask.size
    # The official thumbnail displays 4 columns x 4 rows of independent oak leaves.
    # Alpha bounding boxes, not color heuristics, delimit real photographed silhouettes.
    regions=[]
    for row in range(4):
        for col in range(4):
            x0,x1=round(col*w/4),round((col+1)*w/4)
            y0,y1=round(row*h/4),round((row+1)*h/4)
            cell=mask.crop((x0,y0,x1,y1))
            rect=cell.getbbox()
            if rect is None:continue
            a,b,c,d=rect
            if (c-a)*(d-b)<250 or c-a<15 or d-b<15:continue
            left,top,right,bottom=x0+a,y0+b,x0+c,y0+d
            regions.append({"sourceGrid":[row,col],"uv":[left/w,1-bottom/h,right/w,1-top/h],
                            "pixelBounds":[left,top,right,bottom],
                            "aspectRatio":(right-left)/(bottom-top)})
    if len(regions)<8:raise ValueError("TOO_FEW_REAL_PHOTOGRAPHED_OAK_LEAF_SILHOUETTES:"+str(len(regions)))
    result={"schema":"dev2-cc0-oak-leaf-photographic-alpha-v1",
      "sourceUrl":"https://ambientcg.com/view?id=LeafSet030",
      "archiveUrl":URL,"sourceArchiveSha256":archive_sha,
      "assetId":ASSET,"author":"ambientCG","license":"CC0-1.0",
      "licenseUrl":"https://docs.ambientcg.com/license/",
      "captureMethod":"photometric_stereo",
      "commercialUse":True,"redistribution":True,"modification":True,
      "maps":{key:{"file":m["filename"],"sha256":m["sha256"]} for key,m in photos.items()},
      "dimensions":[w,h],"opacityRange":[lo,hi],"maskCoverage":coverage,
      "regions":regions,"photoSilhouettesVerified":True,
      "approved":False,"placementAllowed":False,"fifthSourceReady":False,
      "next":"Human visual inspect alpha image and update independent forest-floor generator; no fifth iteration yet"}
    (out/"leaf-atlas-preflight.json").write_text(json.dumps(result,indent=2,ensure_ascii=False)+"\n")
    print("REAL_CC0_FALLEN_OAK_LEAF_ALPHA_PREFLIGHT",len(regions),"PHOTOGRAPHED_SILHOUETTES",archive_sha,flush=True)
    return result

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("--output",type=Path,required=True)
    args=parser.parse_args();preflight(args.output)
