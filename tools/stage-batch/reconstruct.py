import argparse,json,subprocess,sys
from pathlib import Path
from inventory import ROOT,inventory
from prepare import prepare
from regression import run
HERE=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser();p.add_argument("--target",required=True);p.add_argument("--blender",default="blender");p.add_argument("--resolution",type=int,default=96);p.add_argument("--output",type=Path,default=ROOT/"stage-output");a=p.parse_args()
    if not 16<=a.resolution<=192: raise ValueError("invalid resolution")
    rows=[r for r in inventory() if a.target in ("all",r["id"])]
    if not rows: raise ValueError("unknown target")
    a.output.mkdir(parents=True,exist_ok=True);audit=[]
    for row in rows:
        id=row["id"];src=ROOT/"assets/stage-source"/id;out=a.output/"reconstruction"/id
        try:
            prepare(row,src.parent,a.output/"prepared")
            run(src,out,a.resolution)
            def blender(script,*args):
                subprocess.run([a.blender,"--background","--python-exit-code","1","--python",str(HERE/script),"--",*map(str,args)],check=True,timeout=600)
            blender("hull_blender.py",out,out)
            blender("surface_blender.py",out/"hull-review.blend",out,a.output/"prepared"/id/"basecolor.png")
            audit.append({"id":id,"status":"review_only","minimum_iou":json.loads((out/"hull.json").read_text())["minimum_iou"]})
        except Exception as e: audit.append({"id":id,"status":"blocked","error":str(e)})
    (a.output/"reconstruction-audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    if any(x["status"]=="blocked" for x in audit): raise SystemExit(2)
if __name__=="__main__":main()
