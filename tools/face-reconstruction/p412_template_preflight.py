"""36-cell template intake only. Never treats resized pixels as source detail."""
import argparse, hashlib, json
from pathlib import Path
from PIL import Image, ImageOps, ImageStat

X=[(3,256),(262,511),(517,765),(771,1020),(1026,1275),(1281,1533)]
Y=[(3,259),(265,511),(517,775),(781,1007),(1013,1247),(1253,1504)]
D=["front","left_profile","right_profile","back","top","under"]
N=[f"{group}_{view}" for group in ("head","bald","hair") for view in D]+[
"expression_neutral","expression_smile","expression_anger","expression_sad","expression_surprise","expression_eyes_closed",
*[f"mouth_row5_{i:02d}" for i in range(1,7)],
"eye_open_closed","nose_front_side","lips_closed_open","ears_pair","brow_lashes","ribbon"]
PIN="16e31309846c5ef111e1e5e5b4e82db16be3e6ba02f11afccdd48acd6d14f5d1"
def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("--output",type=Path,default=Path("work/p412"))
    p.add_argument("--expected-sha256",default=PIN)
    a=p.parse_args(); o=a.output; o.mkdir(parents=True,exist_ok=True)
    report={"template":"6x6-v1","status":"failure","quality_pass":False,"generation_allowed":False,"releaseApproved":False,"cells":[],"errors":[],"ai_restoration_verified":False,"multi_view_calibrated":False,"content_review_verified":False,"legacy_adapter_verified":False}
    try:
        digest=hashlib.sha256(a.source.read_bytes()).hexdigest()
        report["source_sha256"]=digest
        if digest != a.expected_sha256: raise ValueError("Unexpected source bytes")
        im=Image.open(a.source).convert("RGB"); w,h=im.size
        report["source_size"]=[w,h]
        if abs(w/h-1536/1507)>.015: raise ValueError("Wrong aspect ratio; do not use legacy 34-cell splitter")
        native=o/"native"; high=o/"working4k"; native.mkdir(exist_ok=True); high.mkdir(exist_ok=True)
        thumbs=Image.new("RGB",(6*256,6*256),(180,180,180)); seen=set()
        for i,name in enumerate(N):
            x=X[i%6]; y=Y[i//6]
            box=(round(x[0]*w/1536),round(y[0]*h/1507),round(x[1]*w/1536),round(y[1]*h/1507))
            crop=im.crop(box); sha=hashlib.sha256(crop.tobytes()).hexdigest()
            ident=f"{i+1:02d}_{name}"
            crop.save(native/(ident+".png"))
            fit=ImageOps.contain(crop,(4096,4096),Image.Resampling.LANCZOS)
            result=Image.new("RGB",(4096,4096),(180,180,180)); ox=(4096-fit.width)//2; oy=(4096-fit.height)//2
            result.paste(fit,(ox,oy)); result.save(high/(ident+".jpg"),quality=95)
            with Image.open(high/(ident+".jpg")) as check: assert check.size==(4096,4096)
            thumb=ImageOps.contain(crop,(256,256)); thumbs.paste(thumb,((i%6)*256+(256-thumb.width)//2,(i//6)*256+(256-thumb.height)//2))
            native_ok=min(crop.size)>=512
            unique=sha not in seen; seen.add(sha)
            nonblank=max(ImageStat.Stat(crop).stddev)>5
            report["cells"].append({"id":ident,"source_box":box,"native_size":crop.size,"output_size":[4096,4096],"valid_content_box":[ox,oy,ox+fit.width,oy+fit.height],"native_sha256":sha,"native_resolution_pass":native_ok,"unique":unique,"nonblank":nonblank,"review_only":not(native_ok and unique and nonblank)})
        thumbs.save(o/"split_review.jpg",quality=94)
        report["format_pass"]=len(report["cells"])==36 and all(c["unique"] and c["nonblank"] for c in report["cells"])
        report["native_resolution_pass"]=all(c["native_resolution_pass"] for c in report["cells"])
        if not report["native_resolution_pass"]: report["errors"].append("Native resolution below 512px; 4096px interpolation is review-only")
        report["errors"].append("AI detail restoration, pose/identity/part review and 36-cell Blender adapter not verified; block production")
        report["status"]="review_only"
    except Exception as e:
        report["errors"].append(str(e))
    finally:
        (o/"input_audit.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    print(json.dumps({k:v for k,v in report.items() if k!="cells"},ensure_ascii=False))
    return 2
if __name__=="__main__": raise SystemExit(main())
