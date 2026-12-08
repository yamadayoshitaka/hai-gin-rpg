"""Stage the exact reviewed P425 bundle for a non-publishing Blender trial.
The strict P424 production gate is NOT modified or marked passed."""
import hashlib,json,subprocess,sys,zipfile,py_compile
from pathlib import Path
D=Path("tools/face-reconstruction")
P=Path("assets/face-jobs/lucia/chroma36-input.zip")
O=Path("work/p425")
BUNDLE="fb849453fdb2b12ad2577a59f3fa19190bafdf5335c804a4c88970f4140b907b"
SOURCE="e06710dcfc2fdefdc2b63709876a10c9a81f6fdfdbdfb78d8c6b6219b5ff1945"
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def verify():
    assert sha(P)==BUNDLE,"reviewed bundle hash differs"
    rc=subprocess.run([sys.executable,str(D/"p425_candidate_bundle.py")]).returncode
    assert rc==2,"P425 expected review-required result"
    a=json.loads((O/"audit.json").read_text())
    assert a["file_pass_count"]==36 and a["source_sha256"]==SOURCE
    assert a["formal_pass_count"]==0 and not a["blender_allowed"]
    return a
def stage():
    a=verify()
    from p424_native_gate import ROWS
    n=O/"native";n.mkdir(parents=True,exist_ok=True)
    with zipfile.ZipFile(P) as z:
        (O/"source.png").write_bytes(z.read("source.png"))
        assert sha(O/"source.png")==SOURCE
        for k,name in enumerate(sum(ROWS,[]),1):
            p=n/(name+".png");p.write_bytes(z.read(f"cells/cell_{k:02d}.png"))
            assert sha(p)==a["cells"][k-1]["sha256"]
    a.update({"trial_allowed":True,"releaseApproved":False,"production_gate_passed":False,"manifest_sha256":sha(O/"audit.json"),"note":"P426 review-only trial; no formal acceptance, no publication"})
    (O/"trial_gate.json").write_text(json.dumps(a,indent=2))
    p=D/"p423_green_pipeline.py";s=p.read_text()
    def replace(old,new):
        nonlocal s
        assert s.count(old)==1,(old,s.count(old))
        s=s.replace(old,new,1)
    replace('SOURCE=Path("assets/face-jobs/lucia/lucia_green_6x6.webp")','SOURCE=Path("work/p425/source.png")')
    replace('SHA="b8171c9c124d863c67edc099324eab6894d349de52060e6e946d9f4f60191e16"','SHA="'+SOURCE+'"')
    replace('    subprocess.run([sys.executable,str(D/"p424_native_gate.py")],check=True)','    from p426_bundle_trial import verify as verify_trial\n    verify_trial()\n    assert json.loads(Path("work/p425/trial_gate.json").read_text())["trial_allowed"]')
    replace('assert im.size==(1254,1254)','assert im.size==(1536,1536)')
    replace('X=[(3,209),(212,418),(420,626),(629,835),(837,1044),(1047,1252)]','X=[(i*256,(i+1)*256) for i in range(6)]')
    replace('Y=[(4,211),(214,416),(419,630),(633,818),(821,1013),(1015,1220)]','Y=[(i*256,(i+1)*256) for i in range(6)]')
    replace('"layout":"6x6 actual divider coordinates"','"layout":"6x6 nominal source grid; native candidate pixels from verified ZIP"')
    replace('Path("work/p424/audit.json")','Path("work/p425/trial_gate.json")')
    replace('Path("assets/face-jobs/lucia/green_native")','Path("work/p425/native")')
    replace('Path("assets/face-jobs/lucia/lucia_green_6x6.webp")','Path("work/p425/source.png")')
    p.write_text(s);py_compile.compile(str(p),doraise=True)
    print("P426: staged 36 exact candidate PNGs; REVIEW ONLY; strict production gate unchanged")
if __name__=="__main__":stage()
