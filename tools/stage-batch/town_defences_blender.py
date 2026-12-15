"""Build reusable 6m timber palisade and 12m town gate with textured materials."""
import bpy,sys,json,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from shared_surface import apply_shared_surfaces
out=Path(sys.argv[sys.argv.index("--")+1]);out.mkdir(parents=True,exist_ok=True)
def cube(n,p,d,parent=None):
    bpy.ops.mesh.primitive_cube_add(size=1,location=p);o=bpy.context.object;o.name=n;o.dimensions=d
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if parent:o.parent=parent
    o["damageable"]=True;return o
def post(x,y,z=0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=10,radius=.18,depth=2.5,location=(x,y,z+1.25));o=bpy.context.object;o.name="wood_palisade_post";o["damageable"]=True
    bpy.ops.mesh.primitive_cone_add(vertices=10,radius1=.18,radius2=0,depth=.44,location=(x,y,z+2.72));o=bpy.context.object;o.name="wood_palisade_tip";o["damageable"]=True
def fence(x0,x1):
    n=max(1,round((x1-x0)/.32))
    for i in range(n):post(x0+(i+.5)*(x1-x0)/n,0)
    for z in (.6,1.7):cube("wood_palisade_crossbeam",((x0+x1)/2,.18,z),(x1-x0,.18,.18))
def build(name):
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    if name=="town-palisade":fence(-3,3)
    else:
        fence(-6,-3.2);fence(3.2,6)
        for x in (-3.1,3.1):
            cube("stone_gate_foundation",(x,0,.25),(1.1,1.35,.5))
            cube("wood_gate_tower_post",(x,0,2.4),(.72,.85,4.3))
            cube("stone_gate_cap",(x,0,4.65),(1.2,1.2,.35))
        cube("wood_gate_lintel",(0,0,4.35),(6.7,.7,.55))
        for side in (-1,1):
            pivot=bpy.data.objects.new("entry_door_hinge",None);bpy.context.collection.objects.link(pivot)
            pivot.location=(side*2.85,0,0);pivot["interactive_door"]=True;pivot["hinge_pivot"]=True;pivot["dynamicCollision"]=True;pivot["door_sign"]=-side
            # Closed gate leaf, with independent hinge and collision metadata.
            for i in range(8):
                o=cube("wood_gate_door_plank",(-side*(i+.5)*.35,0,1.65),(.35,.19,3.3),pivot)
                o["damage_group"]="gate_leaf_"+str(side);o["dynamicCollision"]=True
            for z in (.65,2.6):
                o=cube("metal_gate_strap",(-side*1.4,-.12,z),(2.8,.07,.14),pivot);o["damage_group"]="gate_leaf_"+str(side);o["dynamicCollision"]=True
    audit=apply_shared_surfaces(bpy.context.scene)
    dest=out/name;dest.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(dest/"model.glb"),export_format="GLB",export_extras=True)
    (dest/"material-audit.json").write_text(json.dumps(audit,indent=2))
for name in ("town-palisade","town-gate"):build(name)
