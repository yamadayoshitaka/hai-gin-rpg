import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from recognition import REGIONS, detect_views

def build(head, views):
    detected, failures=detect_views(views)
    if "front" not in detected:
        return [], {"status":"blocked","failures":failures}
    ref=detected["front"]
    p=np.asarray(ref["projection"])
    d=np.asarray(views["front"]["direction"])
    tree=BVHTree.FromObject(head,bpy.context.evaluated_depsgraph_get())
    scale=np.linalg.norm(p[0,:3])
    inverse=np.linalg.pinv(p[:,:3])
    extent=max(v.co.length for v in head.data.vertices)+.1
    objects=[]; reports={}
    for name, indices in REGIONS.items():
        xy=ref["points"][list(indices)]
        center=xy.mean(axis=0)
        # Order the boundary by angle to avoid crossing the landmark polygon.
        order=np.argsort(np.arctan2(xy[:,1]-center[1],xy[:,0]-center[0]))
        xy=xy[order]
        vertices=[]
        for pixel in np.vstack([center,xy]):
            origin=inverse@(pixel-p[:,3])+d*extent
            hit,normal,_,_=tree.ray_cast(Vector(origin),Vector(-d))
            if hit is None: break
            vertices.append(tuple(hit+normal*.00015))
        if len(vertices)!=len(xy)+1:
            reports[name]={"status":"missing_surface"}; continue
        # Sample interior rings against the actual head surface instead of a flat fan.
        rings=4
        heights={"nose":.004,"lips":.0018,"eye_left":.0012,"eye_right":.0012,"brow_left":.0006,"brow_right":.0006,"mouth":.0002}
        height=heights.get(name,.0005)
        vertices=[tuple(Vector(vertices[0])+Vector(d)*height)]
        coords=[center]
        for j in range(1,rings+1):
            for pixel in center+(xy-center)*(j/rings):
                origin=inverse@(pixel-p[:,3])+d*extent
                hit,normal,_,_=tree.ray_cast(Vector(origin),Vector(-d))
                if hit is None: break
                lift=.00012+height*(1-(j/rings)**2)**2
                vertices.append(tuple(hit+normal*lift)); coords.append(pixel)
            else: continue
            break
        if len(vertices)!=1+rings*len(xy):
            reports[name]={"status":"missing_interior_surface"}; continue
        n=len(xy)
        faces=[(0,i+1,(i+1)%n+1) for i in range(n)]
        for j in range(1,rings):
            for i in range(n):
                a=1+(j-1)*n+i; b=1+(j-1)*n+(i+1)%n
                faces.extend([(a,a+n,b+n),(a,b+n,b)])
        mesh=bpy.data.meshes.new(name); mesh.from_pydata(vertices,[],faces); mesh.update()
        obj=bpy.data.objects.new(name,mesh); bpy.context.collection.objects.link(obj)
        mod=obj.modifiers.new("Component thickness","SOLIDIFY"); mod.thickness=min(height*.6+.0002,.002)
        uv=mesh.uv_layers.new(name="SourceUV")
        rgb=views["front"]["rgb"]; h,w=rgb.shape[:2]
        coords=np.asarray(coords)
        for loop in mesh.loops:
            x,y=coords[loop.vertex_index]; uv.data[loop.index].uv=(x/w,1-y/h)
        objects.append(obj)
        reports[name]={"status":"curved_surface_candidate","boundary_samples":len(xy),"interior_rings":rings}
    if objects:
        rgb=views["front"]["rgb"]; h,w=rgb.shape[:2]
        image=bpy.data.images.new("FaceComponentSource",width=w,height=h,alpha=True)
        rgba=np.ones((h,w,4),np.float32); rgba[:,:,:3]=rgb[::-1]/255.
        image.pixels.foreach_set(rgba.ravel()); image.pack()
        mat=bpy.data.materials.new("FaceComponentSource"); mat.use_nodes=True
        nodes=mat.node_tree.nodes; links=mat.node_tree.links
        tex=nodes.new("ShaderNodeTexImage"); tex.image=image
        emission=nodes.new("ShaderNodeEmission")
        bsdf=nodes.get("Principled BSDF")
        links.new(tex.outputs["Color"],bsdf.inputs["Base Color"])
        links.new(tex.outputs["Color"],bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value=1.0
        links.new(bsdf.outputs[0],nodes.get("Material Output").inputs["Surface"])
        for obj in objects: obj.data.materials.append(mat)
    return objects,{"status":"candidate","parts":reports,"failures":failures,"verified":False}
