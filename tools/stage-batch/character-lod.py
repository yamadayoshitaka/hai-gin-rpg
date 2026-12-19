"""Generate an offline animated character derivative; preserve the original GLB."""
import argparse, importlib.util, json, pathlib, subprocess, tempfile
P=pathlib.Path
spec=importlib.util.spec_from_file_location("static_optimizer",P(__file__).with_name("auto-optimize.py"))
base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
def signature(g):
    nodes=g.get("nodes",[])
    def node(i): return nodes[i].get("name",str(i))
    skins=sorted(tuple(node(i) for i in s["joints"]) for s in g.get("skins",[]))
    animations=sorted((a.get("name",""),tuple(sorted((node(c["target"]["node"]),c["target"]["path"]) for c in a["channels"]))) for a in g.get("animations",[]))
    return skins,animations
def main():
    p=argparse.ArgumentParser();p.add_argument("source",type=P);p.add_argument("output",type=P);p.add_argument("--cli",required=True);p.add_argument("--ratio",type=float,default=.1);a=p.parse_args()
    if not 0<a.ratio<1 or a.source.resolve()==a.output.resolve():raise ValueError("Invalid derivative target")
    before,g=base.metrics(a.source)
    if not g.get("skins") or not g.get("animations"):raise ValueError("Animated rig required")
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.output.parent) as tmp:
        candidate=P(tmp)/"candidate.glb"
        subprocess.run([a.cli,"simplify",str(a.source),str(candidate),"--ratio",str(a.ratio),"--error","0.02"],check=True,timeout=300)
        after,h=base.metrics(candidate)
        if signature(g)!=signature(h):raise ValueError("Rig or animation channels changed")
        if len(g.get("materials",[]))!=len(h.get("materials",[])):raise ValueError("Material count changed")
        if not 0<after["triangles"]<before["triangles"]:raise ValueError("No reduction")
        for n in h.get("nodes",[]):
            if "skin" in n and "mesh" in n:
                for prim in h["meshes"][n["mesh"]]["primitives"]:
                    if not {"JOINTS_0","WEIGHTS_0"}.issubset(prim["attributes"]):raise ValueError("Skin attributes lost")
        if not any("skin" in n and "mesh" in n for n in h.get("nodes",[])):raise ValueError("Skinned mesh lost")
        candidate.replace(a.output)
    report={"sourceHash":base.sha(a.source),"before":before,"after":after,"targetRatio":a.ratio,"targetMet":after["triangles"]<=before["triangles"]*a.ratio,"visualApproval":False}
    a.output.with_suffix(".audit.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report))
if __name__=="__main__":main()
