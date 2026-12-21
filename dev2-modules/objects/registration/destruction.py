"""Connectivity-based support assessment; not a structural stress solver."""
def run(durability, supports, state=None):
    if durability["status"]!="candidate": raise ValueError("candidate required")
    parts={tuple(p["path"]):p for p in durability["parts"]}
    joints={j["id"]:j for j in durability["joints"]}
    anchors={tuple(p) for p in supports}
    if not anchors or not anchors<=parts.keys(): raise ValueError("explicit valid supports required")
    state=state or {}
    broken={tuple(p) for p in state.get("brokenParts",[])}
    detached=set(state.get("brokenJoints",[]))
    if not broken<=parts.keys() or not detached<=joints.keys(): raise ValueError("unknown damage reference")
    if any(not parts[p]["breakable"] for p in broken): raise ValueError("nonbreakable part")
    graph={p:set() for p in parts if p not in broken}
    for jid,j in joints.items():
        a,b=tuple(j["a"]),tuple(j["b"])
        if jid not in detached and a in graph and b in graph:
            graph[a].add(b); graph[b].add(a)
    supported=anchors-broken
    pending=list(supported)
    while pending:
        for p in graph[pending.pop()]-supported:
            supported.add(p); pending.append(p)
    unsupported=set(graph)-supported
    return {"status":"candidate","objectId":durability["objectId"],
        "brokenParts":[list(p) for p in sorted(broken)],"brokenJoints":sorted(detached),
        "supportedParts":[list(p) for p in sorted(supported)],
        "unsupportedParts":[list(p) for p in sorted(unsupported)],
        "collapseCandidate":bool(unsupported),"method":"explicit_joint_connectivity",
        "review_required":True}
