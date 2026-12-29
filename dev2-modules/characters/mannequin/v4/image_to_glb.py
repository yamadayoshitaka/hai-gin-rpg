#!/usr/bin/env python3
"""Chat/CLI image-only entry point. Install V4_COMMON_GLB once; submit images only.
Internal profiles, derived common mesh, GLB exports and reports are batch-owned.
"""
import argparse, json, os
from pathlib import Path
import sys
from datetime import datetime, timezone
from fit_front_image import run
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/"numeric"))
from complete_face_controls import complete, digest
from anatomical_precision_v4 import complete_precision
from dense_face_controls_v4 import complete_dense, ANCHORS
from regression_history import load_prior
from adaptive_regression_v4 import authorization, run as run_authorized

def installed_base(source,cache):
    source=Path(source).resolve()
    if not source.is_file():raise FileNotFoundError("Install the protected numeric common GLB once (V4_COMMON_GLB)")
    sys.path.insert(0,str(ROOT/"numeric"))
    from audit_anatomy_glb_v4 import glb
    doc,b=glb(source)
    extension=doc.get("extras",{}).get("v4_numeric_schema",{}).get("compatibility_extension")
    del doc,b
    if extension in ("face-controls-v3","face-controls-v4-precision","face-controls-v4-dense"):return source
    if extension in ("face-controls-v1","face-controls-v2"):raise ValueError("Legacy attachment transfer; install the original protected common GLB")
    version=digest(ROOT/"numeric"/"complete_face_controls.py")[:12]
    fingerprint=digest(source)
    root=Path(cache)/f"{fingerprint}-{version}";root.mkdir(parents=True,exist_ok=True)
    # CI runs on Linux. Separate job directories and an exclusive cache lock.
    import fcntl
    with (root/"install.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        base=root/"common.glb";receipt=root/"controls.json"
        if base.exists() or receipt.exists():
            if not base.is_file() or not receipt.is_file():
                raise ValueError("Incomplete cached model; preserve evidence and use a new cache directory")
            r=json.loads(receipt.read_text())
            if r["source_sha256"]!=fingerprint or r["output_sha256"]!=digest(base):
                raise ValueError("Cached common hash mismatch")
        else:complete(source,base,receipt)
        return base

def precision_base(source,cache):
    """Generate/cache the derived common without modifying the v3 parent."""
    from audit_anatomy_glb_v4 import glb
    source=Path(source).resolve();doc,b=glb(source)
    extension=doc["extras"]["v4_numeric_schema"].get("compatibility_extension")
    del doc,b
    if extension in ("face-controls-v4-precision","face-controls-v4-dense"):return source
    if extension!="face-controls-v3":raise ValueError("Unexpected base for precision install")
    fingerprint=digest(source)
    version=digest(ROOT/"numeric"/"anatomical_precision_v4.py")[:12]
    root=Path(cache)/f"{fingerprint}-precision-{version}";root.mkdir(parents=True,exist_ok=True)
    import fcntl
    with (root/"install.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        base=root/"common.glb";receipt=root/"controls.json"
        if base.exists() or receipt.exists():
            if not base.is_file() or not receipt.is_file():raise ValueError("Incomplete precision common cache")
            r=json.loads(receipt.read_text())
            if r["source_sha256"]!=fingerprint or r["output_sha256"]!=digest(base):
                raise ValueError("Precision common cache hash mismatch")
        else:complete_precision(source,base,receipt)
        return base

def dense_base(source,cache):
    from audit_anatomy_glb_v4 import glb
    source=Path(source).resolve();doc,b=glb(source)
    extension=doc["extras"]["v4_numeric_schema"].get("compatibility_extension")
    del doc,b
    if extension=="face-controls-v4-dense":return source
    if extension!="face-controls-v4-precision":raise ValueError("Requires audited precision common")
    fingerprint=digest(source)
    version=digest(ROOT/"numeric"/"dense_face_controls_v4.py")[:12]+"-"+digest(ANCHORS)[:12]
    root=Path(cache)/f"{fingerprint}-dense-{version}";root.mkdir(parents=True,exist_ok=True)
    import fcntl
    with (root/"install.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        base=root/"common.glb";receipt=root/"controls.json"
        if base.exists() or receipt.exists():
            if not base.is_file() or not receipt.is_file():raise ValueError("Incomplete dense common cache")
            r=json.loads(receipt.read_text())
            if r["source_sha256"]!=fingerprint or r["output_sha256"]!=digest(base):raise ValueError("Dense cache hash mismatch")
        else:complete_dense(source,base,receipt)
        return base

def select_common(source_image,installed,cache):
    # Previously scored inputs must resume their exact historical base and
    # keep cumulative counts. Exhausted images reject BEFORE new installation.
    source_hash=digest(source_image)
    auth=authorization(source_hash)
    if auth is not None:
        chosen=dense_base(precision_base(installed,cache),cache)
        if digest(chosen)!=auth["base_sha256"]:raise ValueError("Authorized dense base hash mismatch; preserve prior evidence")
        return chosen
    prior=load_prior(source_hash,digest(installed))
    if prior is not None:return installed
    return dense_base(precision_base(installed,cache),cache)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("image",type=Path,help="PNG/JPG/WEBP/BMP/TIFF; no user JSON")
    p.add_argument("--base",default=os.environ.get("V4_COMMON_GLB",str(ROOT/"common.glb")))
    p.add_argument("--cache",default=os.environ.get("V4_COMMON_CACHE",str(ROOT/".cache"/"face-controls")))
    p.add_argument("--output",default=None)
    p.add_argument("--rounds",type=int,default=None);p.add_argument("--per-round",type=int,default=None);p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--diagnostic-preview",action="store_true",help="Explicitly permit unscored classical preview if detector unavailable")
    a=p.parse_args()
    if not (1<=a.jobs<=2 and (a.rounds is None or 1<=a.rounds<=10) and (a.per_round is None or 1<=a.per_round<=100)):p.error("rounds 1..10 (6..10 explicit authorization only), candidates 1..100, jobs 1..2")
    if not a.image.is_file():p.error("Image file missing")
    source=Path(a.base).resolve();source_sha=digest(source)
    base=select_common(a.image,installed_base(source,a.cache),a.cache)
    output=a.output or ("front-fit-"+datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ"))
    auth=authorization(digest(a.image),digest(base))
    if auth:
        if a.diagnostic_preview:p.error("Authorized regression requires measured real GLBs")
        r=run_authorized(a.image,base,output,a.rounds or auth["max_rounds"],a.per_round or 3,a.jobs)
    else:
        if a.rounds is not None and a.rounds>5:p.error("Unapproved generation retains the five-round limit")
        r=run(a.image,base,output,a.rounds or 5,a.per_round or 16,a.jobs,a.diagnostic_preview)
    if digest(source)!=source_sha:raise RuntimeError("Original installed GLB changed")
    (Path(output)/"installation.json").write_text(json.dumps({"original_sha256":source_sha,"installed_sha256":digest(base),"original_unchanged":True,"approved":False},indent=2))
    print(json.dumps(r,ensure_ascii=False,indent=2))
    return 0 if r["target_met"] else 3

if __name__=="__main__":
    # The existing numeric modules use standalone imports; set path before they load.
    raise SystemExit(main())

