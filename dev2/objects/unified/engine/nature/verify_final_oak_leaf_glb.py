"""Require an actual alpha-enabled photographed leaf GLB material and 4 real Cycles PNGs."""
import argparse,hashlib,json,struct
from pathlib import Path
from verify_photoreal_output import verify,inspect_glb

def check(folder):
    folder=Path(folder)
    report=verify(folder)
    review=json.loads((folder/"candidate-review.json").read_text())
    assert review["source"]["leafPhotoAtlas"]["assetId"]=="LeafSet030"
    assert review["source"]["leafPhotoAtlas"]["license"]=="CC0-1.0"
    for lod in ("near","mid","far"):
        raw=(folder/(lod+".glb")).read_bytes()
        length=struct.unpack_from("<I",raw,12)[0]
        gltf=json.loads(raw[20:20+length])
        materials=gltf.get("materials",[])
        leaf=[mat for mat in materials if "LeafSet030 photographed individual oak leaves alpha" in mat.get("name","")]
        assert len(leaf)==1,(lod,"MISSING_CC0_OAK_LEAF_MATERIAL",[(m.get("name"),m.get("alphaMode")) for m in materials])
        mat=leaf[0]
        assert mat.get("alphaMode") in ("MASK","BLEND"),(lod,"MISSING_REAL_ALPHA_TEXTURE",mat.get("alphaMode"))
        assert "baseColorTexture" in mat.get("pbrMetallicRoughness",{}),(lod,"PHOTOGRAPH_TEXTURE_NOT_PACKED")
        assert "normalTexture" in mat,(lod,"LEAF_PHOTO_NORMAL_NOT_PACKED")
        assert report[lod]["glb"]["materials"]>=2,(lod,"MISSING_GROUND_AND_LEAF_MATERIALS")
    ledger=json.loads((Path(__file__).with_name("photo_research_reviews.json")).read_text())
    last=ledger["attempts"][-1]
    assert len(ledger["attempts"])==5 and last["revision"]==5 and last["workflowRun"]==51890799552
    assert last["result"]=="rejected" and ledger["approved"] is False and ledger["placementAllowed"] is False
    assert last["glbNearSha256"]==report["near"]["glb"]["sha256"],"FIFTH_GLB_NOT_SAME_AS_HUMAN_REVIEWED_ASSET"
    assert last["cyclesNearSha256"]==report["near"]["render"]["sha256"],"FIFTH_NEAR_RENDER_NOT_HUMAN_REVIEWED"
    assert last["cyclesDetailSha256"]==report["detail"]["sha256"],"FIFTH_MACRO_NOT_HUMAN_REVIEWED"

    return report

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--input",required=True)
    a.add_argument("--output",required=True)
    x=a.parse_args()
    report=check(x.input)
    Path(x.output).write_text(json.dumps(report,indent=2)+"\n")
    print("REAL_OAK_LEAF_PHOTO_ALPHA_IN_GLB_VERIFIED_NOT_APPROVED")
