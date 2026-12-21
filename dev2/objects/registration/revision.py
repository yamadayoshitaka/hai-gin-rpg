"""Pure revision transition planner; caller must persist atomically with CAS."""
import copy,re
def register(item,revision,expected_active):
    out=copy.deepcopy(item)
    if out.get("activeRevision")!=expected_active: raise ValueError("active revision conflict")
    if revision["objectId"]!=out["id"] or revision["status"]!="candidate": raise ValueError("invalid candidate")
    rid=revision["revisionId"]
    if not re.fullmatch(r"[0-9a-f]{64}",rid): raise ValueError("invalid revision digest")
    history=out.setdefault("revisionHistory",{})
    if rid in history and history[rid]!=revision: raise ValueError("immutable revision conflict")
    if out.get("candidateRevision") not in (None,rid): raise ValueError("candidate already pending")
    history[rid]=copy.deepcopy(revision)
    out["candidateRevision"]=rid
    return out
def approve(item,revision_id,expected_active,approval):
    out=copy.deepcopy(item)
    if out.get("activeRevision")!=expected_active or out.get("candidateRevision")!=revision_id: raise ValueError("revision conflict")
    r=out["revisionHistory"][revision_id]
    if r.get("verification")!="passed" or r.get("rightsMetadataReady") is not True or r.get("missing")!=[]: raise ValueError("candidate not ready")
    if approval.get("revisionId")!=revision_id or approval.get("decision")!="approve" or not approval.get("actor") or not approval.get("evidence"): raise ValueError("explicit approval required")
    out.setdefault("approvalHistory",[]).append(copy.deepcopy(approval))
    out["activeRevision"]=revision_id
    out["candidateRevision"]=None
    return out
def restore(item,revision_id,expected_active,approval):
    out=copy.deepcopy(item)
    if out.get("activeRevision")!=expected_active: raise ValueError("revision conflict")
    if revision_id not in out.get("revisionHistory",{}) or not any(a.get("revisionId")==revision_id and a.get("decision")=="approve" for a in out.get("approvalHistory",[])): raise ValueError("previous approval required")
    if approval.get("decision")!="restore" or approval.get("revisionId")!=revision_id or not approval.get("actor") or not approval.get("evidence"): raise ValueError("explicit restore approval required")
    out.setdefault("approvalHistory",[]).append(copy.deepcopy(approval))
    out["activeRevision"]=revision_id
    return out
