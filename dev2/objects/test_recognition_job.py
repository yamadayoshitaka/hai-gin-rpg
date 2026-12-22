"""CPU regression: the same input/ASSY/motion contract for three categories."""
import hashlib,json,tempfile,shutil
from pathlib import Path
from PIL import Image, ImageDraw
from recognition_job import ROOT,run,validate

def fixture(module,domain):
    oid="TEST_"+domain.upper()
    folder=module/"references"/oid; folder.mkdir(parents=True)
    sources=[]; entries=[]
    # Explicitly synthetic fixture: upright two-section hinged shape.
    for v in ("front","right","back","left"):
        p=folder/(v+".png")
        im=Image.new("RGBA",(96,96))
        d=ImageDraw.Draw(im)
        d.rectangle((24,8,71,46),fill=(115,69,33,255))
        d.rectangle((34,47,61,87),fill=(139,84,43,255))
        im.save(p)
        rel=str(p.relative_to(module)); sources.append({"role":v,"path":rel})
        entries.append({"assetId":oid,"role":"reference-primary","path":rel,"sizeBytes":p.stat().st_size,"sha256":hashlib.sha256(p.read_bytes()).hexdigest()})
    (module/"asset-transfer.json").write_text(json.dumps({"files":entries}))
    return {"schemaVersion":1,"objectId":oid,"domain":domain,"sources":sources,"dimensionsM":[.6,.6,1.0],"materialId":"WOOD_DARK_OAK",
            "parts":[{"id":"upper","regions":{"front":[0,0,1,.49],"right":[0,0,1,.49]}},
                     {"id":"lower","parentId":"upper","pivotM":[0,0,.5],"regions":{"front":[0,.49,1,1],"right":[0,.49,1,1]}}],
            "actions":[{"id":"swing","actionId":"open","durationSec":1,"tracks":[{"partId":"lower","keyframes":[{"timeSec":0},{"timeSec":.5,"rotationDeg":[0,25,0]},{"timeSec":1}]}]}]}

def main():
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp); module=root/"module"; module.mkdir()
        for name in ("materials.json","recognition_blender.py","prepare_reference.py","action-master.json"):
            shutil.copy(ROOT/name,module/name)
        for domain in ("object","building","person"):
            req=fixture(module,domain); request=root/(domain+".json"); request.write_text(json.dumps(req))
            dest=root/domain; run(request,dest,module)
            quality=json.loads((dest/"quality-report.json").read_text())
            assert not quality["registrationReady"] and quality["meshCount"]==2
            assert quality["clipNames"]==["swing"] and quality["embeddedImageCount"]>=1
            assert min(x["iou"] for x in quality["projectionComparison"].values())>.95
            graph=json.loads((dest/"structure-candidate.json").read_text()); assert graph["review_required"]
            assert len(graph["parts"])==2 and len(graph["assemblies"])==3
            binding=json.loads((dest/"action-bindings.json").read_text()); assert binding["bindings"][0]["motionClip"]=="swing"
            print(domain,quality)
        bad=req.copy()
        bad["actions"]=[{"id":"bad","durationSec":1,"tracks":[{"partId":"unknown","keyframes":[{"timeSec":0},{"timeSec":1}]}]}]
        try: validate(bad,json.loads((module/"materials.json").read_text()))
        except ValueError: pass
        else: raise AssertionError("invalid target accepted")

if __name__=="__main__": main()
