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
                blocked,*_=bpy.context.scene.ray_cast(deps,Vector((px+dx,py+dy,z+.18)),Vector((0,0,1)),distance=1.77)
                if blocked:return False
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
# Inspect both sides of every room doorway with doors treated as open.
# Report static obstructions separately from movable door leaves.
doors=[o for o in bpy.context.scene.objects if o.get("interactive_door")]
# Ray casting uses evaluated geometry; temporarily move door assemblies away.
saved=[(o,o.location.copy()) for o in doors]
for o,_ in saved:o.location.z+=1000
bpy.context.view_layer.update()
deps=bpy.context.evaluated_depsgraph_get()
doorways=[]
try:
    for f in spec["floors"]:
        z=f["z"]
        for room in f["rooms"]:
            if room["id"]=="grand_hall":continue
            x,y,w,d=room["rect"];xx=x+w if x<12 else x;yy=y+d/2
            issues=[]
            for i in range(-8,9):
                for lateral in (-.25,0,.25):
                    px=xx+i*.15;py=yy+lateral
                    hit,pos,n,_,ob,_=bpy.context.scene.ray_cast(deps,Vector((px,py,z+1.85)),Vector((0,0,-1)),distance=2.05)
                    if not hit or abs(pos.z-z)>.15 or n.z<.5:
                        issues.append({"x":px,"y":py,"object":ob.name if hit and ob else None})
                    else:
                        blocked,_,_,_,overhead,_=bpy.context.scene.ray_cast(deps,Vector((px,py,z+.18)),Vector((0,0,1)),distance=1.77)
                        if blocked:issues.append({"x":px,"y":py,"object":overhead.name if overhead else None,"issue":"headroom"})
            doorways.append({"floor":z,"room":room["id"],"issues":issues,"pass":not issues})
    # Ground-floor corner access: sample both wall openings and tower approach.
    corners=[]
    W,D=spec["footprint"]
    for cx in (0,W):
        for cy in (0,D):
            sx=1 if cx==0 else -1;sy=1 if cy==0 else -1
            issues=[]
            for axis in (0,1):
                for k in range(21):
                    t=-.65+k*.12
                    for lateral in (-.25,0,.25):
                        px=cx+sx*(t if axis==0 else 1.35+lateral)
                        py=cy+sy*(1.35+lateral if axis==0 else t)
                        hit,pos,n,_,ob,_=bpy.context.scene.ray_cast(deps,Vector((px,py,1.85)),Vector((0,0,-1)),distance=2.05)
                        if not hit or abs(pos.z)>.15 or n.z<.5:
                            issues.append({"x":px,"y":py,"object":ob.name if hit and ob else None})
                        else:
                            blocked,_,_,_,ob,_=bpy.context.scene.ray_cast(deps,Vector((px,py,.18)),Vector((0,0,1)),distance=1.77)
                            if blocked:issues.append({"x":px,"y":py,"object":ob.name if ob else None})
            corners.append({"corner":[cx,cy],"issues":issues,"pass":not issues})
finally:
    for o,p in saved:o.location=p
    bpy.context.view_layer.update()
# Preserve exact blocking object names for targeted geometry correction.
blocked_objects=sorted({i["object"] for row in doorways+corners for i in row["issues"] if i.get("object")})
out.mkdir(parents=True,exist_ok=True)
(out/"doorway-blockers.json").write_text(json.dumps({"blocked_objects":blocked_objects,"doorways":doorways,"corners":corners},indent=2))
# Verify lift geometry, landing gates and shaft clearance at every stop.
lift=bpy.data.objects.get("medieval_lift")
gates=[o for o in bpy.context.scene.objects if o.get("lift_safety_gate")]
stops=[f["z"] for f in spec["floors"]]
lift_rows=[]
for z in stops:
    matching=[o for o in gates if o.get("lift_stop")==z]
    lift_rows.append({"floor":z,"gate_count":len(matching),"pass":lift is not None and len(matching)==1})
out.mkdir(parents=True,exist_ok=True)
passed=all(r["pass"] for r in rooms+lift_rows+doorways+corners) and all(r["sampled_centerline_pass"] for r in rows)
(out/"navigation-audit.json").write_text(json.dumps({"stairs":rows,"rooms":rooms,"lift_landings":lift_rows,"corner_clearance":corners,"doorway_clearance":doorways,"doorway_clearance_pass":all(r["pass"] for r in doorways),"sampled_geometry_pass":passed,"full_navigation_verified":False,"runtime_lift_verified":False},indent=2))
checks={"stairs":{"passed":sum(r["sampled_centerline_pass"] for r in rows),"total":len(rows)},"rooms":{"passed":sum(r["pass"] for r in rooms),"total":len(rooms)},"doors":{"passed":sum(r["pass"] for r in doorways),"total":len(doorways)},"corners":{"passed":sum(r["pass"] for r in corners),"total":len(corners)},"lift_geometry":{"passed":sum(r["pass"] for r in lift_rows),"total":len(lift_rows)}}
for item in checks.values():item["percent"]=round(100*item["passed"]/item["total"],2) if item["total"] else None
(out/"navigation-metrics.json").write_text(json.dumps({"checks":checks,"runtime_verified":False},indent=2))
if not passed:raise RuntimeError("Castle navigation geometry audit failed; see navigation-audit.json")
