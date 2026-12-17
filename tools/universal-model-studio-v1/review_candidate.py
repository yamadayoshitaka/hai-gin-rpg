"""Connect rendering, structural audit and silhouette comparison; candidate only."""
import argparse,json,subprocess,sys
from pathlib import Path
from compare_masks import compare
def main():
    p=argparse.ArgumentParser()
    for n in ("glb","framing","reference","output"):p.add_argument(n,type=Path)
    p.add_argument("--blender",default="blender");a=p.parse_args()
    root=Path(__file__).resolve().parent
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=True)
    def run(script,*args):
        subprocess.run([a.blender,"-b","-t","4","--python-exit-code","1","-P",str(root/script),"--",*map(str,args)],check=True,timeout=900)
    state={"status":"running","auto_approve":False}
    def save(): (out/"review_status.json").write_text(json.dumps(state,indent=2))
    try:
        state["stage"]="structure";save()
        run("quality_gate.py",a.glb.resolve(),out/"structure.json")
        state["stage"]="render";save()
        run("render_masks.py",a.glb.resolve(),a.framing.resolve(),out/"rendered")
        state["stage"]="compare";save()
        result=compare(a.reference.resolve(),out/"rendered",out/"comparison")
        state.update(status="candidate" if result["silhouette_gate"] else "rejected",mean_iou=result["mean_iou"],alignment_verified=False)
    except Exception as e:
        state.update(status="failed",error=str(e));raise
    finally:save()
if __name__=="__main__":main()
