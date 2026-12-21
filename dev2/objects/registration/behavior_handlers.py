"""Candidate behavior stage adapters; no runtime playback or approval."""
import json,subprocess
from pathlib import Path
from checkpoint import save
import action_binding
def handlers(repo):
    def read(root,stage):
        return json.loads((root/stage/(stage+".json")).read_text())
    def actions(root,inputs,deps):
        data=action_binding.run(read(root,"structure"),inputs["actionMaster"],inputs["actionBindings"])
        rel="actions/actions.json";save(root/rel,data);return [rel]
    def effects(root,inputs,deps):
        payload={"structure":read(root,"structure"),"actions":read(root,"actions"),"physics":read(root,"physics"),
          "materials":[m["id"] for m in read(root,"materials")["materials"]],
          "contract":inputs["eventContract"],"registry":inputs["effectRegistry"],"overrides":inputs.get("effectOverrides",{}),
          "contactMaterials":inputs.get("contactMaterials",[]),"motions":inputs.get("motions",{}),"rules":inputs["actionRules"]}
        script=Path(__file__).with_name("behavior_stage.mjs")
        p=subprocess.run(["node",str(script)],input=json.dumps(payload),text=True,capture_output=True,check=True)
        result=json.loads(p.stdout)
        rel="audio_effects/audio_effects.json";save(root/rel,result);return [rel]
    return {"actions":actions,"audio_effects":effects}
