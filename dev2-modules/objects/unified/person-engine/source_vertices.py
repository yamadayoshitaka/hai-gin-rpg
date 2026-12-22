"""Read original MakeHuman coordinates and adult morph without changing topology."""
import json,hashlib,math,argparse
from pathlib import Path
def extract(root,parts):
    provenance=json.loads((root/"PROVENANCE.json").read_text())
    for item in provenance["files"]:
        assert hashlib.sha256((root/item["file"]).read_bytes()).hexdigest()==item["sha256"]
    vertices=[list(map(float,line.split()[1:4])) for line in (root/"base.obj").read_text().splitlines() if line.startswith("v ")]
    for line in (root/"adult-male.target").read_text().splitlines():
        if not line.strip() or line.startswith("#"): continue
        i,*delta=line.split()
        i=int(i)
        assert 0<=i<len(vertices) and len(delta)==3
        vertices[i]=[a+float(b) for a,b in zip(vertices[i],delta)]
    ids=sorted({i for r in parts["faceRegions"].values() for i in r["sourceVertexIds"]})
    assert all(0<=i<len(vertices) for i in ids)
    assert all(math.isfinite(v) for i in ids for v in vertices[i])
    return {"sourceVertexCount":len(vertices),"coordinates":{str(i):vertices[i] for i in ids},"coordinateSpace":"MakeHuman native adult target at weight 1; generator transform not applied","reviewRequired":True}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("parts")
    p.add_argument("output")
    a=p.parse_args()
    Path(a.output).write_text(json.dumps(extract(Path(a.source),json.loads(Path(a.parts).read_text())),indent=2))
