"""P459 source-checked recognition gate and integration into the existing Blender path."""
import json,sys,py_compile
from pathlib import Path
D=Path("tools/face-reconstruction")
def gate():
    p=Path("work/p458");a=json.loads((p/"audit.json").read_text())
    b=json.loads(Path("work/p457/audit.json").read_text())
    assert a["status"]=="recognition_review_complete" and a["source_sha256"]==b["source_sha256"]
    assert a["device"]=="cpu" and a["model_license"]=="Apache-2.0" and a["no_paid_api"]
    assert len(a["views"])==6 and b["four_k_intake_complete"]
    for n,v in a["views"].items():
        assert v["partition_coverage"]>=.90 and v["traced_paths"]>=12 and v["flow_confident_fraction"]>=.12,(n,v)
        for t in ("axis.png","confidence.png","relative_depth.png","region_id.png","paths.json"):
            assert (p/(n+"_"+t)).is_file()
    print("P459 recognition numerical preflight passed; semantic correctness is not proven.")
def patch():
    p=D/"p449_independent_planes.py";s=p.read_text()
    anchor='    runpy.run_path("tools/face-reconstruction/p457_4k_blender_review.py")["run"]'
    assert s.count(anchor)==1
    s=s.replace(anchor,'''    runpy.run_path("tools/face-reconstruction/p459_guided_hair.py")["run"](scene,parts,records,faces,tree,H,sources,original_sources,polar,coords,sample,render,white,black,O,A,montage,save)
'''+anchor)
    p.write_text(s);py_compile.compile(str(p),doraise=True)
    py_compile.compile(str(D/"p459_guided_hair.py"),doraise=True)
if __name__=="__main__":{"gate":gate,"patch":patch}[sys.argv[1]]()
