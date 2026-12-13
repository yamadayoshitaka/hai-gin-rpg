import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector
src,design,out=map(Path,sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
spec=json.loads(design.read_text())
deps=bpy.context.evaluated_depsgraph_get()
rows=[]
for stair in spec["stairs"]:
    x,y,w,d=stair["rect"];lo=stair["from"];hi=stair["to"]
    samples=[]
    for lane in (-.9,0,.9):
      for i in range(41):
        t=i/40
        px=x+w/2+lane;py=y+1.5+(d-3)*t
        expected=lo+(hi-lo)*t
        hit,pos,normal,index,obj,matrix=bpy.context.scene.ray_cast(deps,Vector((px,py,expected+.45)),Vector((0,0,-1)),distance=.9)
        if not hit:
            samples.append({"t":t,"issue":"missing tread"});continue
        if normal.z<.5:
            samples.append({"t":t,"issue":"nonwalkable surface"});continue
        blocked,*_=bpy.context.scene.ray_cast(deps,pos+Vector((0,0,.05)),Vector((0,0,1)),distance=1.95)
        if blocked:samples.append({"t":t,"issue":"headroom"})
    rows.append({"from":lo,"to":hi,"issues":samples,"sample_count":123,"sampled_centerline_pass":not samples})
out.mkdir(parents=True,exist_ok=True)
(out/"navigation-audit.json").write_text(json.dumps({"stairs":rows,"method":"mesh raycast across three stair lanes","full_navigation_verified":False},indent=2))
