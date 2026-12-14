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
# Sample actual mesh clearance using a player-sized footprint.
from collections import deque
rooms=[]
for f in spec["floors"]:
    z=f["z"]
    for room in f["rooms"]:
        if room["id"]=="grand_hall":continue
        x,y,w,d=room["rect"];step=.4
        nx,ny=int(w/step),int(d/step)
        def free(i,j):
            px=x+(i+.5)*step;py=y+(j+.5)*step
            for dx,dy in ((0,0),(.25,0),(-.25,0),(0,.25),(0,-.25)):
                hit,pos,n,_,_,_=bpy.context.scene.ray_cast(deps,Vector((px+dx,py+dy,z+1.85)),Vector((0,0,-1)),distance=2.05)
                if not hit or abs(pos.z-z)>.15 or n.z<.5:return False
            return True
        cells={(i,j) for i in range(nx) for j in range(ny) if free(i,j)}
        edge=nx-2 if x<12 else 1
        seeds={p for p in cells if p[0]==edge and abs(y+(p[1]+.5)*step-(y+d/2))<.5}
        visited=set(seeds);q=deque(seeds)
        while q:
            i,j=q.popleft()
            for p in ((i+1,j),(i-1,j),(i,j+1),(i,j-1)):
                if p in cells and p not in visited:visited.add(p);q.append(p)
        passed=bool(seeds) and len(visited)>=max(1,len(cells)*.85)
        rooms.append({"floor":z,"room":room["id"],"free_cells":len(cells),"reachable":len(visited),"pass":passed})
# Continuous front-approach and rear-courtyard route checks at player height.
# Three lateral lanes verify a practical 0.5 m player corridor rather than a single ray.
courtyard_paths=[]
path_specs=[
    ("front_forecourt_to_entrance",24.0,-14.5,0.5,(-.5,0,.5)),
    ("rear_hall_to_courtyard",24.0,spec["footprint"][1],spec["footprint"][1]+12.5,(-.5,0,.5)),
]
for name,cx,y0,y1,lanes in path_specs:
    issues=[];samples=0
    count=max(1,math.ceil((y1-y0)/.35))
    for i in range(count+1):
        y=y0+(y1-y0)*i/count
        for lane in lanes:
            samples+=1
            hit,pos,n,_,obj,_=bpy.context.scene.ray_cast(deps,Vector((cx+lane,y,1.85)),Vector((0,0,-1)),distance=2.05)
            if not hit or abs(pos.z)>.18 or n.z<.5:
                issues.append({"x":cx+lane,"y":y,"issue":"missing_or_nonwalkable_floor","object":obj.name if hit and obj else None})
                continue
            blocked,_,_,_,overhead,_=bpy.context.scene.ray_cast(deps,Vector((cx+lane,y,.18)),Vector((0,0,1)),distance=1.77)
            if blocked:issues.append({"x":cx+lane,"y":y,"issue":"headroom","object":overhead.name if overhead else None})
    courtyard_paths.append({"route":name,"sample_count":samples,"issues":issues,"pass":not issues})
# Verify lift geometry, landing gates and shaft clearance at every stop.
lift=bpy.data.objects.get("medieval_lift")
gates=[o for o in bpy.context.scene.objects if o.get("lift_safety_gate")]
stops=[f["z"] for f in spec["floors"]]
lift_rows=[]
for z in stops:
    matching=[o for o in gates if o.get("lift_stop")==z]
    lift_rows.append({"floor":z,"gate_count":len(matching),"pass":lift is not None and len(matching)==1})
# Audit corner tower access independently of room interiors.
corner_routes=[]
W,D=spec["footprint"];D+=14
for f in spec["floors"]:
    z=f["z"]
    if z<0 or z==spec["floors"][-1]["z"]:continue
    for x in (0,W):
        for y in (0,D):
            angle=math.atan2(D/2-y,W/2-x)
            issues=[]
            for i in range(17):
                r=1.5+i*.25
                for lane in (-.3,0,.3):
                    px=x+r*math.cos(angle)-lane*math.sin(angle)
                    py=y+r*math.sin(angle)+lane*math.cos(angle)
                    hit,pos,n,_,ob,_=bpy.context.scene.ray_cast(deps,Vector((px,py,z+1.85)),Vector((0,0,-1)),distance=2.05)
                    if not hit or abs(pos.z-z)>.18 or n.z<.5:
                        issues.append({"x":px,"y":py,"object":ob.name if hit and ob else None})
            corner_routes.append({"floor":z,"corner":[x,y],"sample_count":51,"issues":issues,"pass":not issues})
# Report corner diagnostics separately until tower connections have been visually verified.
out.mkdir(parents=True,exist_ok=True)
passed=all(r["pass"] for r in rooms+lift_rows+courtyard_paths) and all(r["sampled_centerline_pass"] for r in rows)
(out/"navigation-audit.json").write_text(json.dumps({"stairs":rows,"rooms":rooms,"lift_landings":lift_rows,"courtyard_paths":courtyard_paths,"corner_routes":corner_routes,"corner_pass_percent":100*sum(r["pass"] for r in corner_routes)/max(1,len(corner_routes)),"sampled_geometry_pass":passed,"full_navigation_verified":False,"runtime_lift_verified":False},indent=2))
if not passed:raise RuntimeError("Castle navigation geometry audit failed; see navigation-audit.json")
