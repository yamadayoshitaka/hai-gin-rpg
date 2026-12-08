"""Adapt P392 anatomy-only trial to the four genuinely observed horizontal views.
Original files and previous models remain unchanged; edits affect runner checkout only."""
from pathlib import Path
import shutil, json, py_compile
D=Path("tools/face-reconstruction")
N=Path("work/p360/native");N.mkdir(parents=True,exist_ok=True)
S=Path("work/p412/native")
audit=json.loads(Path("work/p412/audit.json").read_text())
assert audit["shape_trial_candidate"] and audit["frontal_detection"]["detected"]==14
mapping={"front":"front","left90":"left_facing","right90":"right_facing","back":"back","top":"top","bottom":"underside"}
for dst,src in mapping.items():
    shutil.copyfile(S/("bald_"+src+".png"),N/("bald_"+dst+".png"))
shutil.copyfile(S/"hair_head_front.png",N/"hair_front.png")
def replace(path, old, new):
    s=path.read_text();assert s.count(old)==1,(path,old,s.count(old));path.write_text(s.replace(old,new,1))
p=D/"p372_common_input.py"
replace(p,'ANGLES={"front":0,"left45":45,"left90":90,"back":180,"right90":270}', 'ANGLES={"front":0,"left90":90,"back":180,"right90":270}')
s=p.read_text();assert s.count("\ntry:main()")==1;p.write_text(s.split("\ntry:main()")[0]+"\n")
p=D/"p392_detect_landmarks.py"
replace(p,'names=["bald_front","bald_left45","bald_left90","bald_right90","bald_right45","hair_front","hair_left45","identity"]','names=["bald_front","bald_left90","bald_right90","hair_front"]')
p=D/"p392_anatomical_fit.py"
replace(p,'assert len(list(native.glob("*.png")))==34','assert len(list(native.glob("*.png")))==7')
replace(p,'for n in ("left45","left90","right90"):','for n in ("left90","right90"):')
replace(p,'A["top_bottom_source_available"]=False','A["top_bottom_source_available"]=True;A["top_bottom_fit_used"]=False;A["p413_source_sha256"]='+repr(audit["source_sha256"])+';A["p413_missing_observed_angles"]=[45,315]')
replace(p,'(("front",0),("left45",45),("left90",90),("back",180),("right90",270))','(("front",0),("left90",90),("back",180),("right90",270))')
for name in ("p372_common_input.py","p392_detect_landmarks.py","p392_anatomical_fit.py"):
    py_compile.compile(str(D/name),doraise=True)
print("P413: Four observed horizontal views, no synthetic oblique substitution. Top and underside preserved for future calibrated comparison.")
