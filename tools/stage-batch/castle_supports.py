import bpy,sys,json
from pathlib import Path
from mathutils import Vector
src,out=map(Path,sys.argv[sys.argv.index("--")+1:])
bpy.ops.wm.open_mainfile(filepath=str(src.resolve()))
rows=[]
for o in bpy.context.scene.objects:
    if o.type!="MESH":continue
    pts=[o.matrix_world@Vector(v) for v in o.bound_box]
    lo=[min(v[i] for v in pts) for i in range(3)]
    hi=[max(v[i] for v in pts) for i in range(3)]
    rows.append(dict(id=o.name,lo=lo,hi=hi,material=o.name.split("_")[0],supports=[]))
for a in rows:
    if a["lo"][2]<.1:continue
    for b in rows:
        if a is b or b["lo"][2]>=a["lo"][2]-.05:continue
        if abs(b["hi"][2]-a["lo"][2])>.25:continue
        if all(min(a["hi"][i],b["hi"][i])-max(a["lo"][i],b["lo"][i])>.03 for i in (0,1)):
            a["supports"].append(b["id"])
(out/"support-graph.json").write_text(json.dumps({"method":"bounding-box contact candidates","objects":rows},indent=2))

sys.path.insert(0,str(Path(__file__).resolve().parent))
from castle_damage import DamageWorld
policy=json.loads((Path(__file__).resolve().parents[2]/"assets/stage-source/object-lifecycle-policy.json").read_text())
materials=policy["materials"]
# Export reproducible collapse scenarios using the actual mesh identifiers.
scenarios=[]
for target in [o for o in rows if "column" in o["id"] or "wall" in o["id"]][:24]:
    world=DamageWorld(rows,materials)
    events=world.damage(target["id"],1000000,"blunt")
    scenarios.append({"target":target["id"],"events":events})
(out/"collapse-audit.json").write_text(json.dumps({"scenarios":scenarios,"physics_verified":False},indent=2))

# Produce an inspectable collapsed geometry variant from the largest cascade.
if scenarios:
    chosen=max(scenarios,key=lambda q:len(q["events"]))
    destroyed={e["id"] for e in chosen["events"]}
    import random
    rng=random.Random(42)
    for name in sorted(destroyed):
        o=bpy.data.objects.get(name)
        if o is None:continue
        matrix=o.matrix_world.copy()
        o.parent=None
        o.matrix_world=matrix
        o.location.z=max(.15,o.dimensions.z*.2)
        o.location.x+=rng.uniform(-1,1)
        o.location.y+=rng.uniform(-1,1)
        o.rotation_euler.x+=rng.uniform(-1.2,1.2)
        o["collapsed"]=True
        o["collision_shape"]="mesh"
        o["damageable"]=False
    bpy.ops.wm.save_as_mainfile(filepath=str((out/"collapse-preview.blend").resolve()))
    bpy.ops.export_scene.gltf(filepath=str((out/"collapse-preview.glb").resolve()),export_format="GLB",export_extras=True)
