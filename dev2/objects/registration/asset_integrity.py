"""Verify local asset bytes; rights metadata is not legal clearance."""
from pathlib import Path
import hashlib
def run(root,assets):
    root=Path(root).resolve()
    records=[]; groups={}; warnings=[]; ids=set()
    for a in assets:
        aid=a["id"]
        if aid in ids: raise ValueError("duplicate asset ID")
        ids.add(aid)
        if a["kind"] not in ("image","model","audio","texture","motion","effect"): raise ValueError("invalid asset kind")
        rel=Path(a["path"])
        p=(root/rel).resolve()
        if rel.is_absolute() or not p.is_relative_to(root) or not p.is_file(): raise ValueError("invalid asset path")
        h=hashlib.sha256()
        with p.open("rb") as f:
            for chunk in iter(lambda:f.read(1048576),b""): h.update(chunk)
        digest=h.hexdigest()
        if digest!=a["sha256"]: raise ValueError("hash mismatch "+aid)
        rights=a.get("rights",{})
        ready=all(isinstance(rights.get(k),str) and rights[k].strip() for k in ("source","license","evidence")) and rights.get("commercialUse") is True and rights.get("redistribution") is True and rights.get("reviewStatus")=="approved"
        if not ready: warnings.append({"assetId":aid,"reason":"rights review incomplete"})
        records.append({"id":aid,"kind":a["kind"],"path":rel.as_posix(),"sha256":digest,"bytes":p.stat().st_size,"rights":rights,"rightsMetadataReady":ready})
        groups.setdefault(digest,[]).append(aid)
    return {"status":"candidate","assets":records,"duplicateBytes":[{"sha256":h,"assetIds":v} for h,v in groups.items() if len(v)>1],"warnings":warnings,"rightsMetadataReady":not warnings,"automaticMerge":False,"review_required":True}
