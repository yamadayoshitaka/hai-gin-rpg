from pathlib import Path
import py_compile
p=Path("tools/face-reconstruction/p417_groom_trial.py");s=p.read_text()
old='    flow=runpy.run_path("tools/face-reconstruction/p437_flow_groom.py")'
assert s.count(old)==1
s=s.replace(old,'''    face_surface=runpy.run_path("tools/face-reconstruction/p438_face_surface.py")
    face_surface["run"](scene,skin,views,load,mask,O,A,montage,save)
    flow=runpy.run_path("tools/face-reconstruction/p437_flow_groom.py")''')
s=s.replace('"revision":"P437"','"revision":"P438"',1)
old='    stage("hair_review_complete")'
assert s.count(old)==1
s=s.replace(old,'''    A["checks"]["face_surface_visual_approved"]=False
    A["checks"]["full_release_verified"]=False
    stage("hair_review_complete")''')
p.write_text(s)
for f in (p,Path("tools/face-reconstruction/p437_flow_groom.py"),Path("tools/face-reconstruction/p438_face_surface.py")):py_compile.compile(str(f),doraise=True)
print("P438 face surface isolation and source measured flow trial installed")
