"""Apply explicit ASSY approval requests to a registry snapshot atomically."""
import argparse, copy, json, os, tempfile
from pathlib import Path
from revision import approve
from runtime_asset_integrity import verify

def apply(registry, requests, actor, asset_root=None):
    if not actor or not isinstance(requests,list) or not requests:
        raise ValueError("explicit approvals required")
    registry=copy.deepcopy(registry)
    items=registry["items"]
    by_id={x["id"]:i for i,x in enumerate(items)}
    if len(by_id)!=len(items): raise ValueError("duplicate registry IDs")
    seen=set()
    for req in requests:
        oid=req["objectId"]
        if oid in seen: raise ValueError("duplicate approval")
        seen.add(oid)
        i=by_id[oid]
        item=items[i]
        rid=req["revisionId"]
        revision=item["revisionHistory"][rid]
        if revision.get("integrityReady") is not True:
            raise ValueError("integrity check required")
        if (revision.get("kind") or item.get("kind"))!="ASSY" or item.get("kind")=="PART" or revision.get("kind")=="PART":
            raise ValueError("explicit ASSY classification required")
        if req.get("decision")!="approve": raise ValueError("explicit approval required")
        # Candidate previews are never promoted implicitly to game runtime.
        import re
        runtime_path=req.get("activeModel")
        if not isinstance(runtime_path,str) or not re.fullmatch(r"generated/[A-Za-z0-9_/-]+\.glb",runtime_path) or ".." in runtime_path or runtime_path==item.get("candidateModel"):
            raise ValueError("separate safe approved runtime GLB path required")
        if asset_root is not None:
            verify(asset_root,runtime_path,req.get("activeModelSha256"))
        approved=approve(item,rid,req["expectedActiveRevision"],{"revisionId":rid,"decision":"approve","actor":actor,"evidence":req["evidence"]})
        approved["status"]="approved"
        approved["activeModel"]=runtime_path
        if asset_root is not None: approved["activeModelSha256"]=req["activeModelSha256"]
        items[i]=approved
    return registry

def main():
    p=argparse.ArgumentParser()
    p.add_argument("registry",type=Path)
    p.add_argument("requests",type=Path)
    p.add_argument("--actor",required=True)
    p.add_argument("--asset-root",type=Path,required=True)
    a=p.parse_args()
    result=apply(json.loads(a.registry.read_text()),json.loads(a.requests.read_text()),a.actor,a.asset_root)
    fd,tmp=tempfile.mkstemp(dir=a.registry.parent)
    try:
        with os.fdopen(fd,"w") as f: json.dump(result,f,ensure_ascii=False,indent=2);f.write("\n")
        os.replace(tmp,a.registry)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)
if __name__=="__main__": main()
