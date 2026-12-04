"""P287 bridge: one source -> P284 candidates, or resume existing candidate ZIP.
No API call for resume. Only format validation; never approves content or 3D.
"""
import argparse, base64, hashlib, io, json, os, re, shutil, zipfile
from pathlib import Path
from PIL import Image
from p284_image_intake import SPECS, intake

VIEWS = dict(zip("front front45 side90 back side270 front315".split(), (0,45,90,180,270,315)))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def safe_id(s):
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}",s): raise ValueError("invalid character ID")
    return s

def resume(z, target):
    expected = {f"{g}/{n}.png" for g,(_,_,names) in SPECS.items() for n in names}
    with zipfile.ZipFile(z) as f:
        for rel in sorted(expected):
            # Only exact expected names, never extract arbitrary ZIP paths.
            matches = [i for i in f.infolist() if i.filename in
                       (f"candidate/{target.name}/{rel}", f"{target.name}/{rel}", rel)]
            if len(matches) != 1: raise ValueError(f"missing or ambiguous {rel}")
            i=matches[0]
            if i.file_size > 20_000_000: raise ValueError(f"oversized {rel}")
            dst=target/rel
            dst.parent.mkdir(parents=True,exist_ok=True)
            dst.write_bytes(f.read(i))
    return {"mode":"resume","zip_sha256":sha(z),"api_calls":0}

def generate(source, target, max_calls, model):
    # Cost-bearing API calls require explicit workflow dispatch and API key.
    from openai import OpenAI
    from contextlib import ExitStack
    client=OpenAI(max_retries=0,timeout=240)
    audit={"mode":"generate","source_sha256":sha(source),"model":model,"api_calls":0,"cells":{}}
    fixed=target/"01_bald/front.png"
    common=("Same fictional game character as references. Preserve skull, eye color, skin, facial proportions, "
            "nose, lips, ears, jaw and neck. Single square orthographic studio reference, uniform gray background, "
            "no labels, grids, text, borders or posters. Neutral lighting. Only requested change.")
    descriptions={
        "04_expression":{"joy":"gentle happy smile","anger":"angry frown","sad":"sad expression","fun":"open natural laugh"},
        "05_viseme":{"A":"open ah","I":"spread ee","U":"pursed Japanese u","E":"mid-open e","O":"round o"},
        "06_detail":{"eyes_front":"both eyes front close-up","eye_side":"eye side close-up","nose_side":"nose profile close-up","lips_closed":"closed lips close-up","mouth_open":"open mouth teeth tongue close-up","ear_side":"ear profile close-up"},
        "07_jaw_neck":{"underside_neutral":"camera below chin, head neutral","side90_open":"side90 with jaw naturally open"},
        "09_eyelids":{"closed_front":"front with both eyelids naturally completely closed"}}
    for group in ("01_bald","02_hair","03_groom","06_detail","07_jaw_neck","04_expression","05_viseme","09_eyelids"):
        for cell in SPECS[group][2]:
            dst=target/group/(cell+".png")
            dst.parent.mkdir(parents=True,exist_ok=True)
            if dst.exists(): continue
            if group=="07_jaw_neck" and cell.endswith("_neutral") and cell!="underside_neutral":
                ref=target/"01_bald"/(cell.removesuffix("_neutral")+".png")
                shutil.copyfile(ref,dst);audit["cells"][f"{group}/{cell}"]={"reuse":sha(ref)};continue
            refs=[source]
            if group=="01_bald":
                if fixed.exists(): refs.append(fixed)
                task=f"Bald head and shoulders, no hair, neutral, camera at {VIEWS[cell]} degrees."
            elif group in ("02_hair","03_groom"):
                ref=target/"01_bald"/(cell+".png")
                refs=[ref,source]
                task=f"Camera at {VIEWS[cell]} degrees. Restore only original hairstyle on fixed bald head."
                if group=="03_groom":
                    refs=[ref,target/"02_hair"/(cell+".png"),source]
                    task=f"Camera at {VIEWS[cell]} degrees. Isolated hair only, no head, scalp, ears, skin or body."
            else:
                angle="side90" if cell in ("eye_side","nose_side","ear_side","side90_open") else "front"
                refs=[target/"01_bald"/(angle+".png")]
                task="Bald fixed reference. "+descriptions[group][cell]
            if audit["api_calls"]>=max_calls: raise RuntimeError("API call budget reached; resume saved candidates")
            audit["api_calls"]+=1
            with ExitStack() as stack:
                result=client.images.edit(model=model,image=[stack.enter_context(p.open("rb")) for p in refs],
                    prompt=common+" "+task,size="1024x1024",quality="high",output_format="png",n=1)
            raw=base64.b64decode(result.data[0].b64_json,validate=True)
            with Image.open(io.BytesIO(raw)) as im:
                if im.format!="PNG" or im.width!=im.height or im.width<512: raise ValueError("bad API image")
                im.verify()
            dst.write_bytes(raw)
            audit["cells"][f"{group}/{cell}"]={"sha256":sha(dst),"refs":[sha(p) for p in refs],"content_approved":False}
            (target.parent/"generation_audit.json").write_text(json.dumps(audit,indent=2))
    return audit

def main():
    p=argparse.ArgumentParser()
    p.add_argument("character",type=safe_id);p.add_argument("output",type=Path)
    m=p.add_mutually_exclusive_group(required=True)
    m.add_argument("--resume-zip",type=Path);m.add_argument("--source",type=Path)
    p.add_argument("--max-api-calls",type=int,default=0)
    p.add_argument("--model",default="gpt-image-2.5-sunburst")
    a=p.parse_args()
    target=a.output/"candidate"/a.character
    if a.resume_zip: audit=resume(a.resume_zip,target)
    else:
        if not os.getenv("OPENAI_API_KEY") or not 1<=a.max_api_calls<=40:
            p.error("explicit API key and call budget required for new images")
        audit=generate(a.source,target,a.max_api_calls,a.model)
    manifest=intake(target,a.output/"checked")
    audit.update({"character":a.character,"format_count":len(manifest["cells"]),
                  "content_review_complete":False,"generation_allowed":False,
                  "blender_executed":False,"releaseApproved":False})
    (a.output/"bridge_audit.json").write_text(json.dumps(audit,indent=2))
    print(json.dumps({k:v for k,v in audit.items() if k!="cells"}))
if __name__=="__main__":main()
