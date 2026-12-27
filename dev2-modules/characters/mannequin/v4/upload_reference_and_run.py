#!/usr/bin/env python3
"""Upload approved V4 front reference to dev2-objects and dispatch the 100-step optimizer.
Usage: GH_TOKEN=... python upload_reference_and_run.py --image reference_silver_front.png
Requires repository Contents:write and Actions:write permissions.
"""
import argparse,base64,hashlib,json,os,sys,urllib.error,urllib.parse,urllib.request
from pathlib import Path

REPO="yamadayoshitaka/hai-gin-rpg"
BRANCH="dev2-objects"
DEST="dev2-modules/characters/mannequin/v4/reference_silver_front.png"
WORKFLOW="dev2-mannequin-v4.yml"

def request(method,path,token,data=None,allow404=False):
    url="https://api.github.com/repos/"+REPO+"/"+path
    payload=None if data is None else json.dumps(data).encode("utf-8")
    req=urllib.request.Request(url,data=payload,method=method,headers={
        "Authorization":"Bearer "+token,"Accept":"application/vnd.github+json",
        "X-GitHub-Api-Version":"2022-11-28","User-Agent":"silver-reign-reference-uploader",
        "Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req,timeout=60) as response:
            body=response.read()
            return json.loads(body) if body else {}
    except urllib.error.HTTPError as exc:
        if allow404 and exc.code==404:return None
        msg=exc.read().decode("utf-8","replace")[:800]
        raise RuntimeError("GitHub API "+str(exc.code)+" "+method+" "+path+": "+msg) from exc

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--image",type=Path,required=True,help="Approved reference image, PNG")
    ap.add_argument("--upload-only",action="store_true",help="Skip Actions dispatch")
    a=ap.parse_args()
    token=os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:ap.error("GH_TOKEN or GITHUB_TOKEN is required; do not hardcode secrets")
    raw=a.image.read_bytes()
    if not raw.startswith(bytes.fromhex("89504e470d0a1a0a")):ap.error("Reference must be a real PNG")
    digest=hashlib.sha256(raw).hexdigest()
    dest=urllib.parse.quote(DEST,safe="/")
    previous=request("GET","contents/"+dest+"?ref="+BRANCH,token,allow404=True)
    old_sha=previous.get("sha") if previous else None
    if previous and previous.get("encoding")=="base64":
        old_raw=base64.b64decode(previous["content"])
        if old_raw==raw:
            print("Reference already present; SHA256="+digest)
        else:
            print("Replacing reference image; SHA256="+digest)
    if not previous or base64.b64decode(previous.get("content",""))!=raw:
        data={"message":"assets(v4): install approved front reference for 100-step GLB fit",
              "content":base64.b64encode(raw).decode("ascii"),"branch":BRANCH}
        if old_sha:data["sha"]=old_sha
        result=request("PUT","contents/"+dest,token,data)
        print("Uploaded commit:",result["commit"]["sha"])
    if not a.upload_only:
        request("POST","actions/workflows/"+WORKFLOW+"/dispatches",token,{"ref":BRANCH})
        print("Dispatched V4 100-step optimizer on",BRANCH)
        print("https://github.com/"+REPO+"/actions/workflows/"+WORKFLOW)
    print("Reference SHA256:",digest)

if __name__=="__main__":main()
