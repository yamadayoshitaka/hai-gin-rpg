"""Prepare registry update; persistence and compare-and-swap belong to orchestrator."""
import copy,hashlib,json
from revision import register
def run(registry,manifest,expected_active,expected_registry_hash):
    encoded=json.dumps(registry,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()
    if hashlib.sha256(encoded).hexdigest()!=expected_registry_hash: raise ValueError("registry snapshot conflict")
    if manifest.get("status")!="candidate": raise ValueError("candidate required")
    if manifest.get("integrityReady") is not True: raise ValueError("integrity check required")
    out=copy.deepcopy(registry)
    items=out["items"]
    ids=[x["id"] for x in items]
    if len(ids)!=len(set(ids)): raise ValueError("duplicate registry IDs")
    oid=manifest["objectId"]
    if oid not in ids:
        if expected_active is not None: raise ValueError("unknown active revision")
        if not manifest.get("name") or not manifest.get("categoryId"): raise ValueError("new object metadata required")
        items.append({"id":oid,"name":manifest["name"],"categoryId":manifest["categoryId"],"activeRevision":None,"candidateRevision":None,"status":"candidate"})
        ids.append(oid)
    revision=copy.deepcopy(manifest)
    revision.pop("revisionId",None)
    revision["revisionId"]=hashlib.sha256(json.dumps(revision,sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False).encode()).hexdigest()
    i=ids.index(oid)
    items[i]=register(items[i],revision,expected_active)
    return {"status":"candidate","registry":out,"revisionId":revision["revisionId"],"expectedRegistryHash":expected_registry_hash,"approvalRequired":True}
