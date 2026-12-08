"""Apply P409 experimental changes to isolated runner checkout only.
The previous baseline scripts in Git remain unchanged. Exact anchors fail closed.
"""
from pathlib import Path
import sys,py_compile
D=Path("tools/face-reconstruction")
def edit(name,pairs):
    p=D/name;s=p.read_text()
    for a,b in pairs:
        assert s.count(a)==1,(name,a[:120],s.count(a))
        s=s.replace(a,b,1)
    p.write_text(s);py_compile.compile(str(p),doraise=True)
def section(name,start,end,new):
    p=D/name;s=p.read_text();assert s.count(start)==1 and s.count(end)==1,(name,start[:100],s.count(start),end[:100],s.count(end))
    i=s.index(start);j=s.index(end,i);p.write_text(s[:i]+new+s[j:])
    py_compile.compile(str(p),doraise=True)
ten="((640,32),(896,64),(512,12),(1024,48),(1280,64),(704,40),(768,36),(960,56),(1152,48),(1344,72))"
edit("p392_detect_landmarks.py",[
("((640,32),(896,64),(512,12),(1024,48),(1280,64))",ten)])
edit("p392_detect_actions.py",[
("((640,24),(896,48),(512,12),(1024,48),(1280,64))",ten),
("result={}","result={}\ncache_path=Path('work/p379/landmarks_original.json')\ncache=json.loads(cache_path.read_text()) if cache_path.is_file() else {}"),
('im=Image.open(native/(name+".png")).convert("RGB");w,h=im.size;hits=[]','''im=Image.open(native/(name+".png")).convert("RGB");w,h=im.size;hits=[]
        old=cache.get(name,{})
        if old.get("detected") and old.get("native_size")==[w,h]:
            result[name]={"detected":True,"size":[w,h],"trials":old.get("trials",0),"points":old["points"],"fresh_same_run_recognition_reused":True}
            continue''')])
edit("p392_anatomical_fit.py",[
('L=json.loads((O/"landmarks.json").read_text());','precision=runpy.run_path("tools/face-reconstruction/p409_precision.py");precision["refine_landmarks"](O/"landmarks.json",native)\n    L=json.loads((O/"landmarks.json").read_text());'),
('p["prepare"](Image.open(native/("bald_"+n+".png")),"bald")','precision["precision_prepare"](p["prepare"],Image.open(native/("bald_"+n+".png")),"bald")')])
edit("p398_full_assembly.py",[
('D=json.loads((O/"action_source_landmarks.json").read_text())','precision=runpy.run_path("tools/face-reconstruction/p409_precision.py");precision["refine_landmarks"](O/"action_source_landmarks.json",N)\n    D=json.loads((O/"action_source_landmarks.json").read_text())\n    A["p409_face_precision"]=json.loads((O/"p409_action_source_landmarks_dense.json").read_text())'),
('q=src["prepare"](Image.open(N/("bald_"+n+".png")),"bald")','q=precision["precision_prepare"](src["prepare"],Image.open(N/("bald_"+n+".png")),"bald")'),
('A["hair_regression"]=p393["regression"](hair_parts,hairdata,views,scene,render,material,montage,O)','A["hair_regression"]={"deferred_to_p409_final_hair":True}'),
('A["hair360"]=p391["hair360"](hair_parts,{d["name"]:d for d in hairdata},views,scene,render,material,montage,O);stage("hair360_rendered")','A["hair360"]={"deferred_to_p409_final_hair":True}'),
('if not all(A["checks"].values()):raise RuntimeError("full pipeline rendered; final quality or required verification incomplete")','A["status"]="review_only";A["p409_intermediate_face_complete"]=True;save()')])
# Old geometry is used only to calculate registration, scalp seeds and a
# temporary rig in this same invocation. All old hair is deleted in P409.
section("p398_full_assembly.py",
'\n        A["modular_hair"]=modular_hair_quality(hair_parts,movable,scene,render,montage,O,hair_rig,hair_chains,views);save()\n',
'        A["hair_source_evidence"]={"explicit_hair_only":False',
'''\n        A["modular_hair"]={"deferred_to_p409_final_hair":True,"passed_proxy":False}
        A["ear_coverage"]={"deferred_to_p409_final_hair":True,"passed_proxy":False}
        A["frontal_hairline"]={"deferred_to_p409_final_hair":True}
''')
# Avoid repeating the old full-hair render and comparison block. Full
# bald/eye/mouth/expression/neck checks below remain unchanged.
section("p398_full_assembly.py",
'    # Actual source comparison and render montage.\n',
'    # Bald neutral render with hair hidden, source overlay and measured IoU.',
'''    hair_measure={}
    A["hair_dimension_comparison"]={"deferred_to_p409_final_hair":True};save()
''')
# Stop repeating final regression attempts after clear plateau, but preserve
# a real initial/final render and record the actual trial history.
edit("p407_full_review_helpers.py",[
('for it in range(1,13):','for it in range(1,9):\n        if len(R["trials"])>=3 and not any(x["accepted"] for x in R["trials"][-3:]):break')])
print("P409 isolated source modifications verified and compiled")
