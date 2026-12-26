"""Import real three-LOD photo-PBR review artifacts into the sole DEV2 object registry.
Only separate non-placeable research entries are created. Never reset original five-review history.
"""
import argparse, hashlib, json, shutil
from pathlib import Path
from verify_photoreal_output import verify

ROOT=Path(__file__).resolve().parents[3]
CATEGORIES={
 "grassland":("草原・芝生","NATURE_REBUILD_GRASSLAND_REVISION","Ground037"),
 "road":("土・街道","NATURE_REBUILD_ROAD_REVISION","Ground103"),
 "rock":("岩・石","NATURE_REBUILD_ROCK_REVISION","Ground091"),
 "forestfloor":("森林地面","NATURE_REBUILD_FORESTFLOOR_REVISION","Ground053")}
# The following hashes bind 2026-12-26 human visual REJECTIONS to exact rendered pixels.
REJECTED={
 "grassland":("8e291964866f3753fcd55ae31d13ae5519b80d71afca732c4985d6f984de29e1","bf5a74c7da1576536d50d3bc6b01da27968c7efcc90e44ed5fb880347fbb745f","bcb1d20b07aaaa2b3ae04ec37ba459919c5984c6963ecc1ece292bb1fe306dd9"),
 "road":("9ba5dccb40b61b9e8253f57702b249d24ca5fcc69daeb223819fe9dcd14c6787","174e3edd60c549d01d155dbbd8765f7b2715a87e281df9c0d0e88c4f926df24c","b644606534f106fd0d9543799c3f3f4c2463a21112a524513e2f609fc298bc79"),
 "rock":("01752447703e5c16ef951083b40827f888d787cee9821e5753ea3c5fc59967e2","1e96465d1c0c6d245dbd44e0a10ed2294a1b5a612e1ad71db6e7d2d8f515685d","1e1ad4a360ef91cbbfe8d39cc84074c4013d9305856e1e9ed16dc6b4a3dc2175"),
 "forestfloor":("4357837255b4367a9171b529fe9f57dd2bbd7b406677a812d2ad65e79bade605","ab78160898f0e8a6984948f9d757e493798125132066dc4ff6357fa566955207","3d2c543c131c814e20e799b023fe59b12116869a875bcb3f7449c5fd6dac62c5")}
REASONS={"grassland":"Sparse thin spikes rather than natural grass","road":"Hard pasted-on track edge, no natural soil verge blending","rock":"Boxy cut-stone shapes rather than naturally weathered rocks","forestfloor":"Flat photographic layer, no believable leaf volume"}

def load(path):return json.loads(path.read_text(encoding="utf-8"))
def write(path,value):path.write_text(json.dumps(value,indent=2,ensure_ascii=False)+"\n",encoding="utf-8")

def stage(artifact_root,root=ROOT,source_run=51886226121):
 artifact_root=Path(artifact_root);root=Path(root)
 master=root/"registry.json";registry=load(master)
 by_id={o["id"]:o for o in registry["items"]}
 assert len(by_id)==len(registry["items"]),"DUPLICATE_OBJECT_ID"
 plans=[]
 for cat,(name,original,official) in CATEGORIES.items():
  parent=by_id.get(original)
  assert parent and parent.get("approved") is False,"PROTECTED_ORIGINAL_MISSING:"+original
  if cat in ("road","rock"):
   assert parent.get("photorealRevisionCycle")==5 and parent.get("visualReview")=="rejected","EXHAUSTED_HISTORY_CHANGED:"+original
  bundle=artifact_root/("dev2-photoreal-"+cat+"-unapproved")
  source=bundle/"photoreal-candidate"/"pass-1"
  review=load(source/"candidate-review.json")
  proof=load(bundle/"source-evidence.json")
  assert review.get("category")==cat and review.get("pass")==1
  assert all(review.get(x) is False for x in ("approved","placementAllowed","registrationReady"))
  assert review.get("requiresHumanVisualReview") is True
  assert proof.get("photorealApproved") is False and proof.get("verifiedMetadataOnly") is True
  assert proof.get("license")=="CC0-1.0" and proof.get("captureMethod")=="photogrammetry"
  assert proof.get("sourceUrl")=="https://ambientcg.com/view?id="+official
  assert set(proof.get("maps",{}))=={"baseColor","normal","roughness"}
  assert all(len(proof["maps"][x]["sha256"])==64 for x in ("baseColor","normal","roughness"))
  measured=verify(source)
  recorded=load(source/"automated-evidence.json")
  assert all(measured[lod]==recorded[lod] for lod in ("near","mid","far")),"INVALID_BINARY_EVIDENCE"
  oid="PHOTO_PBR_RESEARCH_"+cat.upper()+"_20261226"
  if oid in by_id:
   assert by_id[oid].get("prototypeOf")==original and by_id[oid].get("candidateRevision")==measured["near"]["glb"]["sha256"],"DO_NOT_OVERWRITE_PREVIOUS_RESEARCH_REVIEW"
   print("IDEMPOTENT_EXISTING_RESEARCH",oid,flush=True)
   continue
  review_hashes=tuple(measured[lod]["render"]["sha256"] for lod in ("near","mid","far"))
  rejected=review_hashes==REJECTED[cat]
  rel="unified/engine/candidates/"+oid
  lods={lod:{"repoPath":"dev2-modules/objects/"+rel+"/"+lod+".glb","sha256":measured[lod]["glb"]["sha256"],"triangles":measured[lod]["glb"]["triangles"],"bytes":measured[lod]["glb"]["bytes"]} for lod in ("near","mid","far")}
  row={"id":oid,"name":name+"（写真PBR研究・未承認）","categoryId":"map_tile","domain":"map_tile",
   "assetType":"terrain_surface","placementRole":"ground_surface","prototypeOf":original,
   "researchOnly":True,"preserveExhaustedRevisionHistory":True,"status":"candidate","active":False,
   "approved":False,"viewerEnabled":True,"registrationReady":False,"placementAllowed":False,
   "visualReview":"rejected" if rejected else "pending",
   "photorealRevisionState":"isolated_research_not_review_budget_reset",
   "qualityReview":{"photorealistic":False,"geometry":False,"pbrMaterials":False,"seams":False,
    "mobilePerformance":False,"evidence":("ChatGPT verified 12 real Cycles images (four categories), 2026-12-26, run 51886226121: rejected. "+REASONS[cat]) if rejected else None},
   "candidateModel":rel+"/near.glb","candidateMetadata":rel+"/candidate-review.json",
   "candidateRevision":lods["near"]["sha256"],"candidateLodModels":lods,
   "reviewImages":{lod:rel+"/"+lod+".png" for lod in ("near","mid","far")},
   "materialSource":proof["sourceUrl"],"materialLicense":"CC0-1.0",
   "photoInputEvidence":rel+"/source-evidence.json","candidateSourceRun":int(source_run),
   "dimensions":{"width":8,"depth":8,"height":0.4},"collision":{"type":"mesh","walkable":False}}
  plans.append((row,source,bundle,root/rel))
 # All four models must pass the fail-closed verification before changing the registry.
 assert len(plans)+sum(1 for c in CATEGORIES if "PHOTO_PBR_RESEARCH_"+c.upper()+"_20261226" in by_id)==4
 for row,source,bundle,target in plans:
  if target.exists():raise FileExistsError("UNREGISTERED_RESEARCH_DIR:"+str(target))
 for row,source,bundle,target in plans:
  target.mkdir(parents=True)
  for lod in ("near","mid","far"):
   shutil.copyfile(source/(lod+".glb"),target/(lod+".glb"))
   shutil.copyfile(source/(lod+".png"),target/(lod+".png"))
  shutil.copyfile(source/"candidate-review.json",target/"candidate-review.json")
  shutil.copyfile(bundle/"source-evidence.json",target/"source-evidence.json")
  by_id[row["id"]]=row
 registry["items"]=list(by_id.values());write(master,registry)
 print("REVIEW_ONLY_REGISTRY_ASSETS_STAGED",len(plans),"REGISTRY_TOTAL",len(registry["items"]),flush=True)

if __name__=="__main__":
 p=argparse.ArgumentParser()
 p.add_argument("--artifacts",type=Path,required=True)
 p.add_argument("--root",type=Path,default=ROOT)
 p.add_argument("--source-run",type=int,required=True)
 a=p.parse_args();stage(a.artifacts,a.root,a.source_run)
