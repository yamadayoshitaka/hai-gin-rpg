"""Run existing face recognition, layout measurement, calibration and GLB export."""
import argparse,subprocess,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
def main():
    p=argparse.ArgumentParser()
    for name in ("reference","target","landmarker","baseline","output"):
        p.add_argument(name,type=Path)
    p.add_argument("--reference-crop",nargs=4,type=int)
    p.add_argument("--target-crop",nargs=4,type=int)
    p.add_argument("--blender",default="blender")
    a=p.parse_args()
    out=a.output.resolve()
    out.mkdir(parents=True,exist_ok=False)
    status={"candidate_only":True,"completed":[],"verified":False}
    def run(name,cmd):
        status["running"]=name
        (out/"status.json").write_text(json.dumps(status,indent=2))
        subprocess.run([str(x) for x in cmd],check=True)
        status["completed"].append(name)
    try:
        for name,image,crop in (("reference",a.reference,a.reference_crop),("target",a.target,a.target_crop)):
            dest=out/name
            cmd=[sys.executable,ROOT/"auto_face_landmarks.py",image.resolve(),a.landmarker.resolve(),dest]
            if crop: cmd+=["--crop",*crop]
            run(name+"_recognition",cmd)
            run(name+"_layout",[sys.executable,ROOT/"face_layout_measure.py",dest/"landmarks.json",dest/"layout.json"])
        def blender(script,*args):
            return [a.blender,"-b","-t","4","--python-exit-code","1","-P",ROOT/script,"--",*args]
        ref=out/"reference/layout.json"
        target=out/"target/layout.json"
        cal=out/"calibration.json"
        run("calibration",blender("calibrate_face_layout_blender.py",a.baseline.resolve(),ref,cal))
        run("deformation",blender("apply_face_layout_blender.py",a.baseline.resolve(),ref,target,cal,out/"candidate.glb"))
        run("review",blender("render_fit_review.py",out/"candidate.glb",out/"review"))
        status["state"]="candidate_generated"
    except Exception as e:
        status.update(state="failed",error=str(e))
        raise
    finally:
        (out/"status.json").write_text(json.dumps(status,indent=2))
if __name__=="__main__": main()
