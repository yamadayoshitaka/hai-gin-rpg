"""Single entry point: registered multi-view image or structured prototype."""
import argparse,json,subprocess,sys,shutil
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument("request",type=Path);p.add_argument("--work",type=Path,required=True)
a=p.parse_args();q=json.loads(a.request.read_text());module=Path(__file__).resolve().parent.parent
if q.get("mode")=="reference_structured":
    import re
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,79}",q["assetId"]):raise ValueError("invalid assetId")
    from reference_request import resolve
    q=resolve(q,module)
    resolved=a.work/"resolved"/(q["assetId"]+".json")
    resolved.parent.mkdir(parents=True,exist_ok=True)
    resolved.write_text(json.dumps(q,ensure_ascii=False,indent=2)+"\n")
    a.request=resolved
if q.get("mode")=="image_recognition":
    if q["domain"]!="object":raise ValueError("Image-to-domain geometry not validated; create supplementary reference and structured template")
    subprocess.run([sys.executable,str(module/"registration/run_recognition.py"),str(a.request),"--work",str(a.work)],check=True)
else:
    if q.get("mode")!="structured_prototype":raise ValueError("unsupported mode")
    import re
    if not re.fullmatch(r"[A-Z][A-Z0-9_]{0,79}",q["assetId"]):raise ValueError("invalid assetId")
    out=a.work/q["assetId"]
    subprocess.run(["blender","-b","--python-exit-code","1","--python",str(module/"unified/generate.py"),"--",str(a.request.resolve()),str(out.resolve())],check=True)
