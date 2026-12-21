"""Audit normalized master graph; orphan findings never trigger deletion."""
def run(records,roots):
    nodes={}; errors=[]; warnings=[]
    def key(r): return (r["kind"],r["id"])
    for r in records:
        k=key(r)
        if k in nodes: errors.append({"code":"duplicate_id","node":list(k)})
        else: nodes[k]=r
    graph={k:[] for k in nodes}
    for k,r in nodes.items():
        for ref in r.get("refs",[]):
            target=key(ref)
            if target not in nodes: errors.append({"code":"missing_reference","node":list(k),"target":list(target)})
            else: graph[k].append(target)
    visited=set(); active=set()
    def visit(k):
        if k in active:
            errors.append({"code":"assembly_cycle","node":list(k)})
            return
        if k in visited:return
        active.add(k)
        for t in graph[k]:
            if t[0]=="ASSY":visit(t)
        active.remove(k);visited.add(k)
    for k in nodes:
        if k[0]=="ASSY":visit(k)
    reachable=set(); pending=[]
    for root in roots:
        k=key(root)
        if k not in nodes: errors.append({"code":"missing_root","node":list(k)})
        else:pending.append(k)
    while pending:
        k=pending.pop()
        if k in reachable:continue
        reachable.add(k);pending.extend(graph[k])
    for k in sorted(nodes.keys()-reachable):
        warnings.append({"code":"unreferenced","node":list(k)})
    return {"status":"candidate","nodeCount":len(nodes),"errors":errors,"warnings":warnings,
        "integrityReady":not errors,"automaticDeletion":False,"review_required":True}
