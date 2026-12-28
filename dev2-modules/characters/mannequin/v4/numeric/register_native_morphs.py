"""Build a native morph registry from a neutral structural GLB without changing geometry."""
import argparse
import json
import struct
from pathlib import Path

def convert(source, schema, output):
    if source.resolve() == output.resolve():
        raise ValueError("Original must be preserved")
    raw = source.read_bytes()
    magic, version, total, size, kind = struct.unpack_from("<5I", raw)
    if (magic, version, total, kind) != (0x46546c67, 2, len(raw), 0x4e4f534a):
        raise ValueError("Invalid GLB")
    doc = json.loads(raw[20:20+size])
    controls = {}
    for key, spec in schema.items():
        targets = [key+"__MIN", key+"__MAX"]
        if spec.get("limits") != [-1, 1]:
            continue
        nodes = []
        for node in doc["nodes"]:
            if "mesh" not in node:
                continue
            mesh = doc["meshes"][node["mesh"]]
            names = mesh.get("extras", {}).get("targetNames", [])
            if not all(t in names for t in targets):
                continue
            if not all(all("POSITION" in p["targets"][names.index(t)] for t in targets) for p in mesh["primitives"]):
                continue
            nodes.append(node["name"])
        if nodes:
            controls[key] = {"type":"morph","min":-1,"max":1,"default":0,
                             "nodes":nodes,"targets":targets,"group":spec["group"]}
    doc.setdefault("extras", {})["v4_native_morph_registry"] = {
        "controls":controls, "approval":False, "semantic_aliases_validated":False}
    encoded = json.dumps(doc, separators=(",",":")).encode()
    encoded += b" " * (-len(encoded)%4)
    tail = raw[20+size:]
    output.write_bytes(struct.pack("<5I",magic,version,20+len(encoded)+len(tail),len(encoded),kind)+encoded+tail)
    return len(controls)

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", type=Path)
    p.add_argument("schema", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    print(convert(a.source,json.loads(a.schema.read_text()),a.output))
