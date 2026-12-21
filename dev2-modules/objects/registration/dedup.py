"""Conservative exact-match reuse; never merge by dimensions alone."""
import hashlib,json
def digest(kind,definition):
    if kind not in ("PART","ASSY","MATERIAL"): raise ValueError("invalid kind")
    if not isinstance(definition,dict) or not definition: raise ValueError("definition required")
    payload=json.dumps({"version":1,"kind":kind,"definition":definition},sort_keys=True,separators=(",",":"),ensure_ascii=False,allow_nan=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()
def run(existing,candidates):
    index={}; ids=set(); result=[]
    for r in existing:
        key=(r["kind"],r["id"])
        if key in ids: raise ValueError("duplicate master ID")
        ids.add(key)
        h=digest(r["kind"],r["definition"])
        if r.get("approved") is True: index.setdefault((r["kind"],h),[]).append(r["id"])
    seen=set()
    for r in candidates:
        kind=r["kind"]; key=(kind,r["id"])
        if key in seen: raise ValueError("duplicate candidate ID")
        seen.add(key)
        h=digest(kind,r["definition"])
        matches=sorted(index.get((kind,h),[]))
        result.append({"kind":kind,"candidateId":r["id"],"fingerprint":h,
            "approvedMatches":matches,"decision":"review_reuse" if matches else "review_new_revision" if key in ids else "review_new",
            "idExists":key in ids,"automaticMerge":False})
    return {"status":"candidate","records":result,"review_required":True}
