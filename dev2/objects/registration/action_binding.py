"""Registration-time action target resolution; never execute actions recursively."""
def run(structure,master,bindings):
    if structure["status"]!="candidate" or bindings["objectId"]!=structure["objectId"]:
        raise ValueError("matching candidate required")
    actions={a["id"] for a in master["actions"]}
    assemblies={a["id"]:a for a in structure["assemblies"]}
    nodes=[]
    def walk(aid,path,stack):
        if aid in stack: raise ValueError("cyclic assembly")
        nodes.append({"kind":"assembly","refId":aid,"path":list(path)})
        for c in assemblies[aid]["children"]:
            key=path+(c["instanceId"],)
            if c["kind"]=="ASSY": walk(c["refId"],key,stack|{aid})
            elif c["kind"]=="PART": nodes.append({"kind":"part","refId":c["refId"],"path":list(key)})
            else: raise ValueError("unknown kind")
    walk(structure["rootAssemblyId"],(),set())
    result=[]; warnings=[]
    for b in bindings["bindings"]:
        aid=b["actionId"]; t=b["target"]; kind=t["kind"]
        if aid not in actions: raise ValueError("unknown action "+aid)
        if kind=="contactPart":
            allowed=set(bindings.get("contactParts",[]))
            matches=[n for n in nodes if n["kind"]=="part" and (not allowed or n["refId"] in allowed)]
            if allowed-{n["refId"] for n in matches}: raise ValueError("unknown contact part")
        elif kind in ("assembly","part"):
            ref=t["assemblyId" if kind=="assembly" else "partId"]
            matches=[n for n in nodes if n["kind"]==kind and n["refId"]==ref and ("path" not in t or n["path"]==t["path"])]
        else: raise ValueError("unknown target kind")
        if not matches: raise ValueError("unresolved action target "+aid)
        if len(matches)>1 and kind!="contactPart": warnings.append({"actionId":aid,"reason":"explicit instance selection required"})
        result.append({**b,"resolvedTargets":matches,"selectionRequired":len(matches)>1 or kind=="contactPart"})
    return {"status":"candidate","objectId":structure["objectId"],"bindings":result,"warnings":warnings,"recursiveExecution":False,"review_required":True}
