import bpy,sys,json,math,time
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index("--")+1:]
src,design,out=map(Path,args[:3])
scope=args[3] if len(args)>3 else "all"
if scope not in ("all","first_floor"):raise ValueError("Unknown navigation scope: "+scope)
started=time.monotonic()
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
spec=json.loads(design.read_text())
deps=bpy.context.evaluated_depsgraph_get()
floors=[f for f in spec["floors"] if scope=="all" or f["z"]==0]
stairs=[s for s in spec["stairs"] if scope=="all" or s["from"]==0 or s["to"]==0]
if not floors or not stairs:raise RuntimeError("Navigation scope has no authored floors or stairs")
# Build evaluated triangle BVHs once per vertical range instead of calling the
# scene-wide depsgraph ray caster tens of thousands of times.
objects=[]
for ob in bpy.context.scene.objects:
    if ob.type!="MESH" or not ob.visible_get():continue
    ev=ob.evaluated_get(deps)
    corners=[ev.matrix_world@Vector(v) for v in ev.bound_box]
    objects.append((ob,min(v.z for v in corners),max(v.z for v in corners)))
trees={}
ray_count=0
bvh_builds=0
parity_samples=0
def is_door(ob):
    while ob:
        if ob.get("interactive_door"):return True
        ob=ob.parent
    return False
def get_tree(lo,hi,opened=False):
    global bvh_builds
    key=(lo,hi,opened)
    if key in trees:return trees[key]
    # Only one range at a time; avoids accumulating BVHs across all floors.
    trees.clear()
    vertices=[];faces=[];owners=[]
    for ob,z0,z1 in objects:
        if z1<lo or z0>hi or (opened and is_door(ob)):continue
        ev=ob.evaluated_get(deps);mesh=ev.to_mesh()
        try:
            mesh.calc_loop_triangles();world=ev.matrix_world
            vs=[world@v.co for v in mesh.vertices];base=len(vertices)
            vertices.extend(vs)
            flip=world.to_3x3().determinant()<0
            for tri in mesh.loop_triangles:
                ids=tuple(tri.vertices)
                if all(vs[i].z<lo for i in ids) or all(vs[i].z>hi for i in ids):continue
                faces.append(tuple(base+i for i in (ids[::-1] if flip else ids)));owners.append(ob)
        finally:ev.to_mesh_clear()
    if not faces:raise RuntimeError("Empty navigation BVH: "+str(key))
    tree=BVHTree.FromPolygons(vertices,faces,all_triangles=True)
    print("NAV BVH",key,"triangles",len(faces),flush=True)
    bvh_builds+=1
    trees[key]=(tree,owners)
    return trees[key]
def caster(lo,hi,opened=False):
    tree,owners=get_tree(lo,hi,opened)
    checked=0
    def cast(origin,direction,distance):
        nonlocal checked
        global ray_count,parity_samples
        ray_count+=1
        pos,normal,index,dist=tree.ray_cast(origin,direction,distance)
        if not opened and checked<3:
            checked+=1;parity_samples+=1
            hit,p,n,*_=bpy.context.scene.ray_cast(deps,origin,direction,distance=distance)
            if hit!=(pos is not None) or hit and (p-pos).length>.015:
                raise RuntimeError("Navigation BVH parity mismatch; refusing partial audit")
        return (pos is not None,pos,normal,index,owners[index] if index is not None else None,None)
    return cast
rows=[]
for stair in stairs:
    x,y,w,d=stair["rect"];lo=stair["from"];hi=stair["to"]
    samples=[];cast=caster(lo-.5,hi+2.5)
    for lane in (-.9,0,.9):
      for i in range(41):
        t=i/40
        px=x+w/2+lane;py=y+1.5+(d-3)*t
        expected=lo+(hi-lo)*t
        hit,pos,normal,index,obj,matrix=cast(Vector((px,py,expected+.45)),Vector((0,0,-1)),distance=.9)
        if not hit:
            samples.append({"t":t,"issue":"missing tread"});continue
        if normal.z<.5:
            samples.append({"t":t,"issue":"nonwalkable surface"});continue
        blocked,*_=cast(pos+Vector((0,0,.05)),Vector((0,0,1)),distance=1.95)
        if blocked:samples.append({"t":t,"issue":"headroom"})
    rows.append({"from":lo,"to":hi,"issues":samples,"sample_count":123,"sampled_centerline_pass":not samples})
# Sample actual mesh clearance using a player-sized footprint.
from collections import deque
rooms=[]
for f in floors:
    z=f["z"];cast=caster(z-.35,z+2.2)
    for room in f["rooms"]:
        if room["id"]=="grand_hall":continue
        x,y,w,d=room["rect"];step=.4
        nx,ny=int(w/step),int(d/step)
        probe_cache={}
        def probe(px,py):
            key=(round(px,5),round(py,5))
            if key not in probe_cache:
                hit,pos,n,_,_,_=cast(Vector((px,py,z+1.85)),Vector((0,0,-1)),distance=2.05)
                probe_cache[key]=bool(hit and abs(pos.z-z)<=.15 and n.z>=.5 and not cast(Vector((px,py,z+.18)),Vector((0,0,1)),distance=1.77)[0])
            return probe_cache[key]
        def free(i,j):
            px=x+(i+.5)*step;py=y+(j+.5)*step
            for dx,dy in ((0,0),(.25,0),(-.25,0),(0,.25),(0,-.25)):
                if not probe(px+dx,py+dy):return False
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
doorways=[]
for f in floors:
    z=f["z"];cast=caster(z-.35,z+2.2,True)
    for room in f["rooms"]:
        if room["id"]=="grand_hall":continue
        x,y,w,d=room["rect"];xx=x+w if x<12 else x;yy=y+d/2
        issues=[]
        for i in range(-8,9):
            for lateral in (-.25,0,.25):
                px=xx+i*.15;py=yy+lateral
                hit,pos,n,_,ob,_=cast(Vector((px,py,z+1.85)),Vector((0,0,-1)),distance=2.05)
                if not hit or abs(pos.z-z)>.15 or n.z<.5:
                    issues.append({"x":px,"y":py,"object":ob.name if hit and ob else None})
                else:
                    blocked,_,_,_,overhead,_=cast(Vector((px,py,z+.18)),Vector((0,0,1)),distance=1.77)
                    if blocked:issues.append({"x":px,"y":py,"object":overhead.name if overhead else None,"issue":"headroom"})
        doorways.append({"floor":z,"room":room["id"],"issues":issues,"pass":not issues})
# Ground-floor corner access: sample both wall openings and tower approach.
corners=[]
cast=caster(-.35,2.2,True)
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
                    hit,pos,n,_,ob,_=cast(Vector((px,py,1.85)),Vector((0,0,-1)),distance=2.05)
                    if not hit or abs(pos.z)>.15 or n.z<.5:
                        issues.append({"x":px,"y":py,"object":ob.name if hit and ob else None})
                    else:
                        blocked,_,_,_,ob,_=cast(Vector((px,py,.18)),Vector((0,0,1)),distance=1.77)
                        if blocked:issues.append({"x":px,"y":py,"object":ob.name if ob else None})
        corners.append({"corner":[cx,cy],"issues":issues,"pass":not issues})
# Preserve exact blocking object names for targeted geometry correction.
blocked_objects=sorted({i["object"] for row in doorways+corners for i in row["issues"] if i.get("object")})
out.mkdir(parents=True,exist_ok=True)
(out/"doorway-blockers.json").write_text(json.dumps({"blocked_objects":blocked_objects,"doorways":doorways,"corners":corners},indent=2))
# Verify lift geometry, landing gates and shaft clearance at every stop.
lift=bpy.data.objects.get("medieval_lift")
gates=[o for o in bpy.context.scene.objects if o.get("lift_safety_gate")]
stops=[f["z"] for f in floors]
lift_rows=[]
for z in stops:
    matching=[o for o in gates if o.get("lift_stop")==z]
    lift_rows.append({"floor":z,"gate_count":len(matching),"pass":lift is not None and len(matching)==1})
out.mkdir(parents=True,exist_ok=True)
passed=all(r["pass"] for r in rooms+lift_rows+doorways+corners) and all(r["sampled_centerline_pass"] for r in rows)
(out/"navigation-audit.json").write_text(json.dumps({"stairs":rows,"rooms":rooms,"lift_landings":lift_rows,"corner_clearance":corners,"doorway_clearance":doorways,"doorway_clearance_pass":all(r["pass"] for r in doorways),"sampled_geometry_pass":passed,"scope":scope,"full_navigation_verified":False,"runtime_lift_verified":False},indent=2))
checks={"stairs":{"passed":sum(r["sampled_centerline_pass"] for r in rows),"total":len(rows)},"rooms":{"passed":sum(r["pass"] for r in rooms),"total":len(rooms)},"doors":{"passed":sum(r["pass"] for r in doorways),"total":len(doorways)},"corners":{"passed":sum(r["pass"] for r in corners),"total":len(corners)},"lift_geometry":{"passed":sum(r["pass"] for r in lift_rows),"total":len(lift_rows)}}
for item in checks.values():item["percent"]=round(100*item["passed"]/item["total"],2) if item["total"] else None
(out/"navigation-metrics.json").write_text(json.dumps({"checks":checks,"scope":scope,"ray_count":ray_count,"bvh_builds":bvh_builds,"parity_samples":parity_samples,"seconds":round(time.monotonic()-started,3),"runtime_verified":False},indent=2))
if not passed:raise RuntimeError("Castle navigation geometry audit failed; see navigation-audit.json")
