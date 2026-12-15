"""Generate real roof/wall openings in reusable GLB state variants, not tint-only ruins."""
import bpy,bmesh,sys,math,json,random,re
from pathlib import Path
from mathutils import Vector
sys.path.insert(0,str(Path(__file__).resolve().parent))
src,dst=map(Path,sys.argv[sys.argv.index("--")+1:]);dst.mkdir(parents=True,exist_ok=True)
states={"ruined-light":(.23,.0),"ruined":(.48,.22),"ruined-heavy":(.77,.42),"charred":(.63,.25)}
def hash01(s):
    return sum((i+1)*ord(c) for i,c in enumerate(s))%1009/1009
def cut(obj,ratio,roof):
    # Subdivide actual triangles first; a gabled roof is often only two large faces.
    if not ratio or obj.type!="MESH":return 0,0
    if obj.data.users>1:obj.data=obj.data.copy()
    bm=bmesh.new();bm.from_mesh(obj.data)
    if not bm.faces:bm.free();return 0,0
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    if len(bm.faces)<180:
        bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=7,use_grid_fill=True)
        bmesh.ops.triangulate(bm,faces=list(bm.faces))
    before=len(bm.faces)
    coords=[v.co for v in bm.verts];lo=[min(v[i] for v in coords) for i in range(3)];hi=[max(v[i] for v in coords) for i in range(3)]
    axes=sorted(range(3),key=lambda i:hi[i]-lo[i],reverse=True)[:2]
    def value(f):
        p=f.calc_center_median()
        u=(p[axes[0]]-lo[axes[0]])/max(.00001,hi[axes[0]]-lo[axes[0]])
        v=(p[axes[1]]-lo[axes[1]])/max(.00001,hi[axes[1]]-lo[axes[1]])
        # Connected asymmetric patch with irregular boundary. No uniform random perforation.
        return (u-.25)**2+(v-.42)**2*.65+.012*math.sin(u*31+v*11)
    faces=sorted(list(bm.faces),key=value)
    count=min(before-1,max(1,round(before*ratio)))
    bmesh.ops.delete(bm,geom=faces[:count],context="FACES")
    bm.normal_update();bm.to_mesh(obj.data);bm.free();obj.data.update()
    obj["ruin_removed_faces"]=count;obj["damageable"]=True
    return count,before
def run(state,roofRatio,wallRatio):
    bpy.ops.object.select_all(action="SELECT");bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(src.resolve()))
    bpy.context.view_layer.update()
    meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    roofs=[o for o in meshes if re.search(r"gabled_roof|roof_slab|roof_surface|roof_plane|roof_panel|roof_tower_spire",o.name,re.I)]
    if not roofs:roofs=[o for o in meshes if "roof" in o.name.lower() and max(o.dimensions)>2]
    if not roofs:raise RuntimeError("No structural roof mesh: "+str(src))
    walls=[o for o in meshes if re.search(r"^wall_|outer_wall|facade_wall",o.name,re.I) and max(o.dimensions)>1.5]
    removed=0;original=0;wallRemoved=0
    for o in roofs:
        n,t=cut(o,roofRatio,True);removed+=n;original+=t
    for o in walls:
        if hash01(o.name)<.55:
            n,_=cut(o,wallRatio,False);wallRemoved+=n
    # Keep the roof trim/rafters on light damage, remove broken trim segments at higher severity.
    if roofRatio>.4:
        for o in meshes:
            if re.search(r"roof_ridge|roof_gutter|roof_eave|window_glass|glass_window",o.name,re.I) and hash01(o.name)<roofRatio:
                bpy.data.objects.remove(o,do_unlink=True)
    if state=="charred":
        for mat in bpy.data.materials:
            if not mat.use_nodes:continue
            bs=next((n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED"),None)
            if bs is None:continue
            color=bs.inputs["Base Color"]
            factor=.38 if re.search(r"wood|roof|fabric|plaster",mat.name,re.I) else .67
            if color.is_linked:
                links=mat.node_tree.links;source=color.links[0].from_socket
                mix=mat.node_tree.nodes.new("ShaderNodeMixRGB");mix.blend_type="MULTIPLY";mix.inputs[0].default_value=1;mix.inputs[2].default_value=(factor,factor*.94,factor*.85,1)
                links.new(source,mix.inputs[1]);links.new(mix.outputs[0],color)
                # glTF exporter can recognize constant color multiplied by a texture via a factor only.
                # Bake not required here: retain texture, darken via exported base color factor below.
                mat.node_tree.nodes.remove(mix);links.new(source,color)
            else:color.default_value=tuple(v*factor for v in color.default_value[:3])+(1,)
            mat["charred_factor"]=factor
            bs.inputs["Roughness"].default_value=.96
    # Use surviving stone/wood surface material for local fallen debris.
    sourceMat=next((m for m in bpy.data.materials if "stone" in m.name.lower()),None)
    if sourceMat is None:sourceMat=next((m for m in bpy.data.materials if "roof" in m.name.lower()),None)
    bbox=[o.matrix_world@Vector(c) for o in roofs for c in o.bound_box]
    minx,maxx=min(v.x for v in bbox),max(v.x for v in bbox);miny,maxy=min(v.y for v in bbox),max(v.y for v in bbox)
    floor=min((o.matrix_world@Vector(c)).z for o in bpy.context.scene.objects if o.type=="MESH" for c in o.bound_box)
    rng=random.Random(918+int(roofRatio*100))
    for i in range(round(8+roofRatio*18)):
        x=minx+(maxx-minx)*rng.uniform(.15,.47);y=miny+(maxy-miny)*rng.uniform(.2,.65)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=rng.uniform(.12,.28),location=(x,y,floor+.13))
        o=bpy.context.object;o.name="stone_ruin_rubble";o.scale=(1.6,.8,.55);o.rotation_euler.z=rng.random()*math.tau;o["damageable"]=True;o["ruin_rubble"]=True
        if sourceMat:o.data.materials.append(sourceMat)
    if removed<=0 or removed>=original:raise RuntimeError("Roof geometry not partially removed")
    path=dst/("state-"+state+".glb")
    bpy.ops.export_scene.gltf(filepath=str(path.resolve()),export_format="GLB",export_extras=True,export_lights=True)
    if state=="charred":
        # Preserve original embedded maps, multiply the exported PBR factor instead of dropping the texture.
        from extract_master_assemblies import read_glb,write_glb
        doc,blob=read_glb(path)
        for mat in doc.get("materials",[]):
            factor=.38 if re.search(r"wood|roof|fabric|plaster",mat.get("name",""),re.I) else .67
            pbr=mat.setdefault("pbrMetallicRoughness",{});v=pbr.get("baseColorFactor",[1,1,1,1]);pbr["baseColorFactor"]=[v[0]*factor,v[1]*factor*.94,v[2]*factor*.85,v[3]]
        write_glb(path,doc,blob)
    return {"state":state,"roof_faces_removed":removed,"roof_faces_before":original,"wall_faces_removed":wallRemoved,"rubble":round(8+roofRatio*18),"glb":path.name}
rows=[run(state,*ratios) for state,ratios in states.items()]
(dst/"building-state-audit.json").write_text(json.dumps(rows,indent=2))
print("BUILDING STATES",src,rows,flush=True)
