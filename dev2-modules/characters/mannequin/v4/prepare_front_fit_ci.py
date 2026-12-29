#!/usr/bin/env python3
"""Validated CI transport for the image-only fitter; no user landmark/profile JSON."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys

REQUEST = ".github/dev2-v4-front-fit-request.json"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff"}
FIELDS = {"image_path", "image_sha256", "base_path", "base_sha256",
          "artifact_run_id", "artifact_name", "rounds", "per_round", "jobs"}

def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def installation_defaults(raw):
    """The common mannequin is configured once; never inferred from a user image."""
    raw=dict(raw)
    for field,env in (("base_path","V4_COMMON_GLB_PATH"),("base_sha256","V4_COMMON_GLB_SHA256")):
        if not raw.get(field) and os.environ.get(env):raw[field]=os.environ[env]
    return raw

def validate(raw):
    if not isinstance(raw, dict) or set(raw)-FIELDS:
        raise ValueError("unknown CI input fields")
    cfg = {}
    for k in ("image_path", "base_path"):
        p = raw.get(k, "")
        if not isinstance(p, str) or not p or any(ord(c)<32 for c in p):
            raise ValueError(f"missing/invalid {k}")
        prefix, colon, relative = p.partition(":")
        if not colon or prefix not in ("repo", "artifact"):
            raise ValueError(f"{k} requires repo: or artifact: prefix")
        parts = relative.split("/")
        if not relative or relative.startswith("/") or "\\" in relative or any(x in ("", ".", "..") for x in parts):
            raise ValueError(f"unsafe {k}")
        suffix = Path(relative).suffix.lower()
        if (k=="image_path" and suffix not in IMAGE_EXTS) or (k=="base_path" and suffix != ".glb"):
            raise ValueError(f"unsupported {k}")
        cfg[k] = p
    for k in ("image_sha256", "base_sha256"):
        v = raw.get(k, "")
        if not isinstance(v, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", v):
            raise ValueError(f"{k} must be exact SHA256")
        cfg[k] = v.lower()
    # Only the exact approved source AND generated dense base may use 6–10 rounds.
    # This validation needs no scientific dependencies before environment setup.
    authority=Path(__file__).with_name("regression-authorizations.json")
    matching=[]
    if authority.is_file():
        matching=[r for r in json.loads(authority.read_text())["generations"]
                  if r["source_sha256"]==cfg["image_sha256"] and r["base_sha256"]==cfg["base_sha256"]]
    if len(matching)>1:raise ValueError("ambiguous regression generation")
    round_limit=int(matching[0]["max_rounds"]) if matching else 5
    if not 1<=round_limit<=10:raise ValueError("invalid authorized round limit")
    for k,default,upper in (("rounds",5,round_limit),("per_round",16,100),("jobs",2,2)):
        v = raw.get(k,default)
        if isinstance(v,bool) or not re.fullmatch("[0-9]+",str(v)) or not 1 <= int(v) <= upper:
            raise ValueError(f"{k} out of bounds")
        cfg[k] = int(v)
    run_id = str(raw.get("artifact_run_id") or "")
    artifact = raw.get("artifact_name") or ""
    needs_artifact = any(cfg[k].startswith("artifact:") for k in ("image_path","base_path"))
    if needs_artifact:
        if not re.fullmatch("[1-9][0-9]{0,19}",run_id) or not isinstance(artifact,str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,128}",artifact):
            raise ValueError("artifact path requires validated run id and artifact name")
    elif run_id or artifact:
        raise ValueError("unused artifact parameters")
    cfg.update(artifact_run_id=run_id,artifact_name=artifact)
    return cfg

def resolve_path(spec,repo,artifact):
    origin, relative = spec.split(":",1)
    root = (repo if origin=="repo" else artifact).resolve(strict=True)
    p = (root/relative).resolve(strict=True)
    if not p.is_relative_to(root) or not p.is_file():
        raise ValueError("file escapes input root or is not regular")
    return p

def stage(cfg,repo,artifact,stage_dir):
    stage_dir.mkdir(parents=True,exist_ok=False)
    checked = {}
    for field,destination in (("image","reference"),("base","common")):
        source = resolve_path(cfg[field+"_path"],repo,artifact)
        expected = cfg[field+"_sha256"]
        if digest(source) != expected:
            raise ValueError(f"{field} SHA256 mismatch")
        output = stage_dir/(destination+source.suffix.lower())
        shutil.copyfile(source,output)
        if digest(output)!=expected:
            raise ValueError(f"{field} staged SHA256 mismatch")
        output.chmod(0o444)
        checked[field] = {"source": str(source), "staged": str(output),
                          "sha256": expected}
    return checked

def verify(checked):
    for key,item in checked.items():
        for path in ("source","staged"):
            if digest(Path(item[path])) != item["sha256"]:
                raise ValueError(f"{key} {path} changed")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode",choices=["config","run"])
    ap.add_argument("--workspace",type=Path,required=True)
    ap.add_argument("--artifact-dir",type=Path,required=True)
    ap.add_argument("--config",type=Path,required=True)
    ap.add_argument("--output",type=Path,required=True)
    args=ap.parse_args()
    if args.mode=="config":
        event=os.environ.get("GITHUB_EVENT_NAME")
        if os.environ.get("GITHUB_REF")!="refs/heads/dev2-objects":
            raise ValueError("DEV2 objects branch required")
        if event=="workflow_dispatch":
            raw=json.loads(os.environ["FRONT_FIT_DISPATCH"])
        elif event=="push":
            raw=json.loads((args.workspace/REQUEST).read_text(encoding="utf-8"))
        else:raise ValueError("unsupported workflow event")
        cfg=validate(installation_defaults(raw))
        args.config.write_text(json.dumps(cfg,indent=2),encoding="utf-8")
        with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as f:
            for k in ("artifact_run_id","artifact_name"):
                f.write(f"{k}={cfg[k]}\n")
        return 0
    cfg=validate(json.loads(args.config.read_text(encoding="utf-8")))
    args.output.mkdir(parents=True,exist_ok=False)
    checked=stage(cfg,args.workspace,args.artifact_dir,args.output/"staged")
    # Only the copied image is positional input. The asset is installed runtime data.
    fitter=Path(__file__).with_name("image_to_glb.py")
    command=["timeout","--signal=INT","--kill-after=90s","300m",
             sys.executable,str(fitter),checked["image"]["staged"],
             "--base",checked["base"]["staged"],"--output",str(args.output/"fit"),
             "--rounds",str(cfg["rounds"]),"--per-round",str(cfg["per_round"]),"--jobs",str(cfg["jobs"])]
    rc=1
    try:
        rc=subprocess.run(command,check=False).returncode
    finally:
        verify(checked)
        evidence={"fitter_exit_code":rc,"input_hashes_verified":True,
                  "source_and_staged_unchanged":True,"approved":False,
                  "image_sha256":cfg["image_sha256"],"base_sha256":cfg["base_sha256"]}
        (args.output/"transport.json").write_text(json.dumps(evidence,indent=2),encoding="utf-8")
    return rc

if __name__=="__main__":
    raise SystemExit(main())

