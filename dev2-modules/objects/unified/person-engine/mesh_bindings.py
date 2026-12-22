"""Validate reviewed landmark-to-vertex bindings without guessing topology."""
import hashlib
import json
from pathlib import Path

def validate(mesh_path, mapping, vertex_count, semantics):
    digest=hashlib.sha256(Path(mesh_path).read_bytes()).hexdigest()
    if mapping.get("meshSha256")!=digest or mapping.get("reviewed") is not True:
        raise ValueError("mesh identity or review missing")
    allowed={}
    for region,indices in semantics["regions"].items():
        allowed[region]=set(sum(indices.values(),[]) if isinstance(indices,dict) else indices)
    used=set()
    result={}
    for region,bindings in mapping["regions"].items():
        if region not in allowed:
            raise ValueError("unsupported region")
        result[region]={}
        for landmark,vertex in bindings.items():
            if int(landmark) not in allowed[region] or type(vertex) is not int or not 0<=vertex<vertex_count or vertex in used:
                raise ValueError("invalid or duplicate vertex binding")
            used.add(vertex)
            result[region][landmark]=vertex
    if not used:
        raise ValueError("empty bindings")
    return result
