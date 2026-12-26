"""Validate that final photographed oak-leaf RGBA comes EXACTLY from official CC0 color+opacity."""
from pathlib import Path
import hashlib,json,sys
from PIL import Image

def verify(path):
    root=Path(path)
    m=json.loads((root/"leaf-atlas-preflight.json").read_text())
    assert m["sourceArchiveSha256"]=="8a1930f98e3888ac6f8ec3e45da1a04adab0a397c74cb6e59cf044009a7a1854"
    assert hashlib.sha256((root/"official-LeafSet030_1K-JPG.zip").read_bytes()).hexdigest()==m["sourceArchiveSha256"]
    assert m["license"]=="CC0-1.0" and m["photoSilhouettesVerified"] is True and len(m["regions"])==16
    hashes={}
    for k in ("color","opacity","normal","roughness"):
        data=(root/(k+".jpg")).read_bytes()
        actual=hashlib.sha256(data).hexdigest()
        assert actual==m["maps"][k]["sha256"],k
        hashes[k]=actual
    with Image.open(root/"color.jpg") as im:color=im.convert("RGBA")
    with Image.open(root/"opacity.jpg") as im:alpha=im.convert("L")
    alpha=alpha.point(lambda v:255 if v>127 else 0)
    color.putalpha(alpha)
    expected=root/"photographed-oak-leaves-alpha.png"
    from io import BytesIO
    stream=BytesIO();color.save(stream,format="PNG")
    expected_bytes=stream.getvalue()
    assert expected.read_bytes()==expected_bytes,"LEAF_ALPHA_NOT_DIRECTLY_DERIVED_FROM_CC0_IMAGES"
    digest=hashlib.sha256(expected_bytes).hexdigest()
    assert digest=="b43bd3a21f92d2786614d51bfefed32cb16b986cb354aaf5e0c383734bb6d299"
    assert hashes["opacity"]=="09693f43e466ef8ab66d709147ad41820976c740acf14b91ea7665e07e459b75"
    meta={"assetId":"LeafSet030","atlasRgbaSha256":digest,"opacitySha256":hashes["opacity"],
          "license":"CC0-1.0","photoSilhouettesVerified":True,"approved":False}
    (root/"leaf-verified.json").write_text(json.dumps(meta,indent=2)+"\n")
    print("VERIFIED_REAL_16_LEAF_ALPHA_TEXTURE_NO_APPROVAL",digest)
    return meta
if __name__=="__main__":verify(sys.argv[1])
