"""Independent solid ribbon locks from measured world-space paths."""
import bpy
import numpy as np

def build_lock(name, points, widths, normals, thickness=.0015):
    p=np.asarray(points,dtype=float)
    w=np.asarray(widths,dtype=float)
    n=np.asarray(normals,dtype=float)
    if len(p)<3 or p.shape!=n.shape or w.shape!=(len(p),) or np.any(w<=0):
        raise ValueError("Invalid measured lock "+name)
    tangent=np.gradient(p,axis=0)
    side=np.cross(tangent,n)
    lengths=np.linalg.norm(side,axis=1)
    if np.any(lengths<1e-9): raise ValueError("Degenerate lock "+name)
    side/=lengths[:,None]
    n=np.cross(side,tangent)
    n/=np.linalg.norm(n,axis=1)[:,None]
    verts=[]
    for center,axis,normal,width in zip(p,side,n,w):
        for t in np.linspace(-1,1,7):
            verts.append(tuple(center+axis*t*width/2+normal*thickness*(1-t*t)))
    faces=[]
    for i in range(len(p)-1):
        for j in range(6):
            k=i*7+j
            faces.append((k,k+1,k+8,k+7))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.validate()
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    for poly in mesh.polygons: poly.use_smooth=True
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new("Lock thickness","SOLIDIFY")
    mod.thickness=thickness
    mod.offset=-1
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return obj

def build_measured_locks(records):
    if not records: raise ValueError("No measured hair locks")
    names=[r["name"] for r in records]
    if len(set(names))!=len(names): raise ValueError("Duplicate lock names")
    return [build_lock(r["name"],r["points"],r["widths"],r["normals"]) for r in records]
