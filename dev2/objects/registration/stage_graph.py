"""Validate stage DAG and plan execution without modifying assets."""
def plan(stages,completed=(),failed=()):
    nodes={}
    for stage in stages:
        sid=stage["id"]
        if sid in nodes: raise ValueError("duplicate stage "+sid)
        nodes[sid]=stage
    done=set(completed); bad=set(failed)
    if (done|bad)-nodes.keys() or done&bad: raise ValueError("invalid checkpoint state")
    ordered=[]; active=set(); visited=set()
    def visit(sid):
        if sid not in nodes: raise ValueError("unknown dependency "+sid)
        if sid in active: raise ValueError("stage cycle "+sid)
        if sid in visited:return
        active.add(sid)
        for dep in nodes[sid].get("dependsOn",[]):visit(dep)
        active.remove(sid);visited.add(sid);ordered.append(sid)
    for sid in nodes:visit(sid)
    blocked=set(bad); result=[]
    for sid in ordered:
        deps=nodes[sid].get("dependsOn",[])
        if any(d in blocked for d in deps):
            blocked.add(sid);state="blocked"
        elif sid in bad:state="failed"
        elif sid in done and all(d in done for d in deps):state="cached"
        else:
            done.discard(sid);state="pending"
        result.append({"id":sid,"dependsOn":deps,"state":state})
    return result
