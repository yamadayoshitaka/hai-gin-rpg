"""Run generic reference processing; never register an unvalidated prototype."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from prepare_reference import prepare
from analyze_reference import analyze
from measure_reference import measure
from build_design import build, build_unified_design
from validate_candidate import validate

def run(source, output, object_id, height_m, material_id, blender):
    source,output=Path(source).resolve(),Path(output).resolve()
    output.mkdir(parents=True,exist_ok=True)
    report={"objectId":object_id,"completed":[],"status":"running"}
    try:
        for view in ("front","right","back","left"):
            candidates=[p for p in source.iterdir() if p.is_file() and p.stem.lower()==view and p.suffix.lower() in (".png",".jpg",".jpeg",".webp")]
            if len(candidates)>1:
                raise ValueError(f"Duplicate reference: {view}")
            if candidates:
                prepare(candidates[0],output/view)
                analyze(output/view)
                report["completed"].append(view)
        measure(output,height_m)
        build(output,object_id,material_id)
        evidence_path=output/"structured-evidence.json"
        fused_path=output/"fused-dimensions.json"
        if evidence_path.exists() and fused_path.exists():
            unified=build_unified_design(json.loads((output/"measurements.json").read_text()),json.loads(evidence_path.read_text()),json.loads(fused_path.read_text()))
            (output/"unified-design.json").write_text(json.dumps(unified,ensure_ascii=False,indent=2),encoding="utf-8")
            report["completed"].append("unified_design")
        else:
            report["unifiedDesignSkipped"]="Structured OCR evidence or fused dimensions unavailable"
        report["completed"].extend(["measure","design"])
        subprocess.run([blender,"-b","--python-exit-code","1","--python",str(Path(__file__).with_name("reconstruct_silhouette.py").resolve()),"--",str(output)],check=True)
        report["completed"].append("visual_hull")
        validation=validate(output)
        report["validation"]=validation
        report["status"]="prototype_only"
    except Exception as exc:
        report["status"]="failed"
        report["error"]=str(exc)
        raise
    finally:
        (output/"pipeline-report.json").write_text(json.dumps(report,indent=2),encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source")
    p.add_argument("output")
    p.add_argument("--object-id",required=True)
    p.add_argument("--height-m",type=float,required=True)
    p.add_argument("--material-id")
    p.add_argument("--blender",default="blender")
    a=p.parse_args()
    run(a.source,a.output,a.object_id,a.height_m,a.material_id,a.blender)
