"""Candidate Blender generator; machining copied from ../generate.py."""
import bpy, json, math, sys, bmesh
from pathlib import Path
from mathutils import Matrix, Euler
REPO=Path(__file__).resolve().parents[3]
def interp(points,t):
    for (a,x),(b,y) in zip(points,points[1:]):
        if t<=b:
            u=max(0,min(1,(t-a)/(b-a)))
            return x+(y-x)*u
    return points[-1][1]

def machined(part,pos):
    m=part.get('machining',{})
    size=part['size']
    verts=[]; faces=[]
    if 'lathe' in m:
        p=m['lathe']; axis='XYZ'.index(p['axis']); others=[i for i in range(3) if i!=axis]; n=p['segments']
        for t,r in p['profile']:
            for j in range(n):
                a=2*math.pi*j/n; v=[0.,0.,0.]
                v[axis]=(t-.5)*size[axis]
                v[others[0]]=math.cos(a)*r*size[others[0]]/2
                v[others[1]]=math.sin(a)*r*size[others[1]]/2
                verts.append(v)
        rings=len(p['profile'])
        faces=[tuple(reversed(range(n)))]
        for k in range(rings-1):
            for j in range(n):
                q=(j+1)%n; faces.append((k*n+j,k*n+q,(k+1)*n+q,(k+1)*n+j))
        faces.append(tuple(range((rings-1)*n,rings*n)))
    elif 'bend' in m or 'carve' in m:
        bend=m.get('bend'); n=bend['segments'] if bend else 24
        for k in range(n+1):
            t=k/n
            if bend:
                y=interp(bend['points'],t)
                verts.extend([(x*size[0]/2,y+z*size[1]/2,(t-.5)*size[2]) for x,z in [(-1,-1),(1,-1),(1,1),(-1,1)]])
            else:
                h=interp(m['carve']['topProfile'],t)*size[2]
                verts.extend([((t-.5)*size[0],y*size[1]/2,z) for y,z in [(-1,-size[2]/2),(1,-size[2]/2),(1,h-size[2]/2),(-1,h-size[2]/2)]])
        faces=[(3,2,1,0)]
        for k in range(n):
            for j in range(4):
                q=(j+1)%4; faces.append((4*k+j,4*k+q,4*(k+1)+q,4*(k+1)+j))
        faces.append(tuple(range(4*n,4*n+4)))
    else:
        bpy.ops.mesh.primitive_cube_add(size=1,location=pos)
        obj=bpy.context.object; obj.dimensions=size
        bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        return obj
    mesh=bpy.data.meshes.new(part['id']); mesh.from_pydata(verts,[],faces); mesh.update()
    bm=bmesh.new(); bm.from_mesh(mesh); bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces)); bm.to_mesh(mesh); bm.free()
    obj=bpy.data.objects.new(part['id'],mesh); bpy.context.collection.objects.link(obj); obj.location=pos
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active=obj
    if 'lathe' in m:
        for poly in mesh.polygons: poly.use_smooth=len(poly.vertices)==4
    return obj


def main():
    structure_path, material_path, out = map(Path,sys.argv[sys.argv.index("--")+1:])
    out=out.resolve()
    if (REPO/"work/registration").resolve() not in out.parents:
        raise ValueError("candidate work directory required")
    structure=json.loads(structure_path.read_text())
    materials=json.loads(material_path.read_text())
    if structure["status"]!="candidate" or materials["status"]!="candidate" or structure["objectId"]!=materials["objectId"]:
        raise ValueError("matching candidates required")
    out.mkdir(parents=True,exist_ok=True)
    if (out/"candidate.glb").exists(): raise ValueError("candidate already exists")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    surfaces={}
    for m in materials["materials"]:
        surface=bpy.data.materials.new(m["id"]); surface.use_nodes=True
        bsdf=surface.node_tree.nodes.get("Principled BSDF")
        for key,field in (("Base Color","baseColor"),("Roughness","roughness"),("Metallic","metallic")):
            bsdf.inputs[key].default_value=m["pbr"][field]
        surfaces[m["id"]]=surface
    parts={p["id"]:p for p in structure["parts"]}
    assemblies={a["id"]:a for a in structure["assemblies"]}
    records=[]
    def build(aid,parent,stack):
        if aid in stack: raise ValueError("cyclic assembly")
        for c in assemblies[aid]["children"]:
            local=Matrix.Translation(c["position"]) @ Euler(tuple(math.radians(v) for v in c["rotation"]),"XYZ").to_matrix().to_4x4() @ Matrix.Diagonal((*c["scale"],1))
            if c["kind"]=="ASSY":
                obj=bpy.data.objects.new(c["instanceId"],None)
                bpy.context.collection.objects.link(obj)
                obj.parent=parent; obj.matrix_basis=local
                build(c["refId"],obj,stack|{aid})
            else:
                p=parts[c["refId"]]
                obj=machined(p,(0,0,0)); obj.name=c["instanceId"]
                bevel=p.get("machining",{}).get("bevel")
                if bevel and "lathe" not in p["machining"]:
                    mod=obj.modifiers.new("Bevel","BEVEL")
                    mod.width=min(bevel["widthM"],min(p["size"])/5)
                    mod.segments=bevel["segments"]
                    bpy.ops.object.modifier_apply(modifier=mod.name)
                obj.data.materials.append(surfaces[p["materialId"]])
                obj.parent=parent; obj.matrix_basis=local
                records.append({"node":obj.name,"partId":p["id"],"materialId":p["materialId"]})
    build(structure["rootAssemblyId"],None,set())
    if not records: raise ValueError("empty model")
    bpy.ops.export_scene.gltf(filepath=str(out/"candidate.glb"),export_format="GLB")
    (out/"model.json").write_text(json.dumps({"status":"candidate","objectId":structure["objectId"],"nodes":records,"review_required":True,"warnings":["PBR scalar values only; textures and physical validation pending"]},indent=2))
if __name__=="__main__": main()
