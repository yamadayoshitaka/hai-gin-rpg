import bpy
import numpy as np
import cv2

def apply(obj, sources):
    mesh=obj.data
    n=len(mesh.vertices)
    xyz=np.empty(n*3,np.float32); mesh.vertices.foreach_get("co",xyz); xyz=xyz.reshape(-1,3)
    normals=np.empty(n*3,np.float32); mesh.vertices.foreach_get("normal",normals); normals=normals.reshape(-1,3)
    matrix=np.asarray(obj.matrix_world)
    xyz=xyz@matrix[:3,:3].T+matrix[:3,3]
    normals=normals@np.linalg.inv(matrix[:3,:3])
    normals/=np.maximum(np.linalg.norm(normals,axis=1,keepdims=True),1e-8)
    sums=np.zeros((n,3),np.float32); weights=np.zeros(n,np.float32)
    for view,path in sources:
        rgb=cv2.cvtColor(cv2.imread(path),cv2.COLOR_BGR2RGB)
        p=view["projection"]; d=np.asarray(view["direction"],float)
        uv=np.rint(xyz@p[:,:3].T+p[:,3]).astype(np.int32)
        x,y=uv.T
        ids=np.flatnonzero((x>=0)&(y>=0)&(x<rgb.shape[1])&(y<rgb.shape[0])&(normals@d>0.05))
        ids=ids[view["mask"][y[ids],x[ids]]>0]
        # Keep only near-frontmost samples in each projected pixel.
        depth=xyz[ids]@d
        flat=y[ids].astype(np.int64)*rgb.shape[1]+x[ids]
        z=np.full(rgb.shape[0]*rgb.shape[1],-np.inf,np.float32)
        np.maximum.at(z,flat,depth)
        keep=depth>=z[flat]-.001
        ids=ids[keep]
        w=np.maximum(normals[ids]@d,0)**6
        color=rgb[y[ids],x[ids]].astype(np.float32)/255
        color=np.where(color<=.04045,color/12.92,((color+.055)/1.055)**2.4)
        sums[ids]+=color*w[:,None]; weights[ids]+=w
    good=weights>0
    rgba=np.ones((n,4),np.float32)
    rgba[good,:3]=sums[good]/weights[good,None]
    rgba[~good,:3]=np.median(rgba[good,:3],axis=0) if good.any() else .5
    attr=mesh.color_attributes.new(name="SourceColor",type="FLOAT_COLOR",domain="POINT")
    attr.data.foreach_set("color",rgba.ravel())
    mesh.color_attributes.active_color=attr
    mat=bpy.data.materials.new("Projected original color"); mat.use_nodes=True
    nodes=mat.node_tree.nodes; links=mat.node_tree.links
    color=nodes.new("ShaderNodeVertexColor"); color.layer_name=attr.name
    emission=nodes.new("ShaderNodeEmission")
    bsdf=nodes.get("Principled BSDF")
    links.new(color.outputs["Color"],bsdf.inputs["Base Color"])
    links.new(color.outputs["Color"],bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value=1.0
    mesh.materials.clear(); mesh.materials.append(mat)
    return {"coverage":float(good.mean()),"status":"vertex_color_review","atlas_size":0,"color_seam_verified":False}
