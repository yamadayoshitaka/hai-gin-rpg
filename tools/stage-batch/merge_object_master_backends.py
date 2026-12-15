"""Register non-GLB runtime definitions and the independently extracted furniture pack.
Do not substitute a different collision/door/stair model merely because its name matches.
"""
import argparse,json
from pathlib import Path
from extract_master_assemblies import extract

def merge(root,definitions):
    stage=root/"stage-output";master=stage/"object-master.json";data=json.loads(master.read_text())
    source=next((x for x in data["models"] if x.get("name")=="castle-grand-hall-v1" and x.get("url","").endswith("/materials/material-review.glb")),None)
    if source is None:source=next((x for x in data["models"] if "castle-grand-hall-v1/materials/material-review.glb" in x.get("url","")),None)
    if source is None:raise RuntimeError("Castle source is not registered")
    src=(stage/source["url"]).resolve()
    pack=stage/"object-master"/"castle-furniture.glb"
    report=extract(src,pack);report["pack"]="object-master/castle-furniture.glb";report["source_url"]=source["url"]
    pack.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    defs=json.loads(definitions.read_text())
    if not defs or any(key!=v["id"] for key,v in defs.items()):raise ValueError("Invalid runtime definition registry")
    data["runtime_definitions"]=[dict(v,backend="procedural",source_module="src/object-master-definitions.js") for v in defs.values()]
    data["assembly_packs"]=[report]
    policy_path=Path(__file__).resolve().parents[2]/"assets/stage-source/object-lifecycle-policy.json"
    policy=json.loads(policy_path.read_text())
    data["lifecycle_policy"]=policy
    def describe(e):
        return {"base_states":policy["states"],"conditional_states":policy["conditionalStates"],"material_rules":list(policy["materials"]),"explicit_state_assets":list((e.get("state_variants") or {}).keys()),"explicit_lods":list((e.get("lod_variants") or {}).keys()),"validation":"runtime_pending"}
    for e in data["models"]:e["lifecycle"]=describe(e)
    for e in data["runtime_definitions"]:e["lifecycle"]=describe(e)
    for e in report["assemblies"]:e["lifecycle"]=describe(e)
    data["summary"]["models_with_registered_lod_pair"]=sum(set(("lod-1","lod-2")).issubset(e.get("lod_variants") or {}) for e in data["models"])
    data["summary"]["models_with_explicit_state_assets"]=sum(bool(e.get("state_variants")) for e in data["models"])
    data["summary"]["runtime_definitions"]=len(defs)
    data["summary"]["independent_furniture_assemblies"]=len(report["assemblies"])
    data["summary"]["furniture_parts"]=report["parts"]
    pack.with_suffix(".json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
    master.write_text(json.dumps(data,ensure_ascii=False,indent=2))
    print("MASTER BACKENDS",json.dumps({k:data["summary"][k] for k in ("runtime_definitions","independent_furniture_assemblies","furniture_parts")}))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("definitions",type=Path);a=p.parse_args();merge(a.root,a.definitions)
