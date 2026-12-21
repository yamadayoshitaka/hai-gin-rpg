"""Single candidate registration entry point."""
import argparse,json,re
from pathlib import Path
import jsonschema
from checkpoint import save,file_hash
from runner import run
import geometry_handlers,model_handlers,behavior_handlers,registration_handlers
HERE=Path(__file__).resolve().parent
REPO=HERE.parents[2]
def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("inputs",type=Path)
    args=parser.parse_args()
    inputs=json.loads(args.inputs.read_text())
    request=inputs["request"]
    jsonschema.validate(request,json.loads((HERE/"request.schema.json").read_text()))
    rid=request["requestId"]
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}",rid):raise ValueError("unsafe request ID")
    root=REPO/"work/registration"/rid
    root.mkdir(parents=True,exist_ok=True)
    def validate(root,inputs,deps):
        rel="validate/validate.json";save(root/rel,{"status":"candidate","request":inputs["request"]});return [rel]
    handlers={"validate":validate}
    for module in (geometry_handlers,model_handlers,behavior_handlers,registration_handlers):handlers.update(module.handlers(REPO))
    stages=json.loads((HERE/"stages.json").read_text())["stages"]
    extra={"physics":["structure"],"lod":["structure"],"audio_effects":["structure","physics"],"verify":["structure","materials","model","image_analysis","measurement"]}
    for s in stages:s["dependsOn"]=list(dict.fromkeys(s["dependsOn"]+extra.get(s["id"],[])))
    if set(handlers)!={s["id"] for s in stages}:raise ValueError("handler mismatch")
    files=sorted(p for p in HERE.iterdir() if p.is_file() and p.suffix in (".py",".mjs",".json"))
    version={p.name:file_hash(p) for p in files}
    result=run(stages,handlers,root,root/"checkpoint.json",inputs,{s["id"]:version for s in stages})
    save(root/"result.json",result)
    print(json.dumps({"status":result["status"],"requestId":rid}))
    return 0 if result["status"]=="success" else 1
if __name__=="__main__":raise SystemExit(main())
