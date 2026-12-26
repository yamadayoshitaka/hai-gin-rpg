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
        leaf=[mat for mat in materials if "Photographed individual oak leaves" in mat.get("name","")]
        assert len(leaf)==1,(lod,"MISSING_CC0_OAK_LEAF_MATERIAL",[(m.get("name"),m.get("alphaMode")) for m in materials])
        mat=leaf[0]
        assert mat.get("alphaMode") in ("MASK","BLEND"),(lod,"MISSING_REAL_ALPHA_TEXTURE",mat.get("alphaMode"))
        assert "baseColorTexture" in mat.get("pbrMetallicRoughness",{}),(lod,"PHOTOGRAPH_TEXTURE_NOT_PACKED")
        assert "normalTexture" in mat,(lod,"LEAF_PHOTO_NORMAL_NOT_PACKED")
        assert report[lod]["glb"]["materials"]>=2,(lod,"MISSING_GROUND_AND_LEAF_MATERIALS")
    return report

if __name__=="__main__":
    a=argparse.ArgumentParser()
    a.add_argument("--input",required=True)
    a.add_argument("--output",required=True)
    x=a.parse_args()
    report=check(x.input)
    Path(x.output).write_text(json.dumps(report,indent=2)+"\n")
    print("REAL_OAK_LEAF_PHOTO_ALPHA_IN_GLB_VERIFIED_NOT_APPROVED")
