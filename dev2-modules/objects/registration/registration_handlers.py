"""Candidate-only final stages; synthetic checks never authorize publication."""
import json
from checkpoint import save,digest,artifact
from dedup import run as dedup
from asset_integrity import run as assets
from master_integrity import run as audit
from registry_merge import run as merge
def handlers(repo):
    def verify(root,inputs,deps):
        oid=inputs["request"]["objectId"]
        checked=[]
        for stage,records in deps.items():
            for r in records:
                if artifact(root,r["path"])!=r:raise ValueError("artifact changed")
                checked.append(r)
        behavior=json.loads((root/"audio_effects/audio_effects.json").read_text())
        if behavior["objectId"]!=oid:raise ValueError("object mismatch")
        reuse=dedup(inputs["existingDefinitions"],inputs["candidateDefinitions"])
        rights=assets(repo,inputs["assets"])
        integrity=audit(inputs["masterRecords"],inputs["masterRoots"])
        missing=list(behavior["missing"])+rights["warnings"]+integrity["errors"]
        missing.append({"kind":"review","reason":"actual model fidelity and runtime verification pending"})
        data={"status":"candidate","objectId":oid,"name":inputs.get("name"),"categoryId":inputs.get("categoryId"),
          "verification":"pending","integrityReady":integrity["integrityReady"],"rightsMetadataReady":rights["rightsMetadataReady"],
          "missing":missing,"artifacts":checked,"reuse":reuse,"rights":rights,"integrity":integrity}
        rel="verify/verify.json";save(root/rel,data);return [rel]
    def register(root,inputs,deps):
        manifest=json.loads((root/"verify/verify.json").read_text())
        structure=json.loads((root/"structure/structure.json").read_text())
        if structure.get("objectId")!=manifest["objectId"] or structure.get("status")!="candidate":
            raise ValueError("structure identity mismatch")
        assemblies=structure["assemblies"]
        if sum(a["id"]==structure["rootAssemblyId"] for a in assemblies)!=1:
            raise ValueError("invalid root ASSY")
        manifest["kind"]="ASSY"
        registry=inputs["objectRegistry"]
        result=merge(registry,manifest,inputs.get("expectedActiveRevision"),digest(registry))
        rel="register_candidate/register_candidate.json";save(root/rel,result);return [rel]
    return {"verify":verify,"register_candidate":register}
