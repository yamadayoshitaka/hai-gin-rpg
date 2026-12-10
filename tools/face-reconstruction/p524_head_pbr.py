"""Whole-head/face PBR finishing. Preserve all neutral vertex coordinates.
Repair shared surface normals across independent face patches; don't average
eyeballs, oral components or hair with skin at close but distinct surfaces."""
import numpy as np
import bpy
def finish_head_pbr(objects,report_path=None):
    skin=[]
    for o in objects:
        if o.type!="MESH":continue
        name=o.name.lower()
        if any(q in name for q in ("eyeball","oral","tooth","teeth","tongue","hair_","lash","lid_cover")):continue
        if any(q in name for q in ("skin","nose","lip","lid_","brow","ear_")):skin.append(o)
    # Use common coordinates for exact duplicate patch borders; never
    # merge the actual meshes or change the accepted head dimensions.
    records=[];positions=[];normals=[]
    for o in skin:
        for poly in o.data.polygons:poly.use_smooth=True
        o.data.update()
        p=np.array([tuple(o.matrix_world@v.co) for v in o.data.vertices],np.float32)
        n=np.array([tuple(v.normal) for v in o.data.vertices],np.float32)
        basis=np.array(o.matrix_world.to_3x3(),np.float32)
        wn=n@np.linalg.inv(basis)
        records.append((o,len(p),basis));positions.append(p);normals.append(wn)
    if not records:return {"skin_objects":0,"shared_vertices":0}
    p=np.concatenate(positions);n=np.concatenate(normals)
    q=np.rint(p/0.000025).astype(np.int64)
    _,inverse,count=np.unique(q,axis=0,return_inverse=True,return_counts=True)
    nn=np.column_stack([np.bincount(inverse,weights=n[:,c]) for c in range(3)])
    nn=nn/np.maximum(np.linalg.norm(nn,axis=1)[:,None],1e-8)
    j=0
    for o,N,basis in records:
        x=nn[inverse[j:j+N]]@basis
        x=x/np.maximum(np.linalg.norm(x,axis=1)[:,None],1e-8)
        o.data.normals_split_custom_set_from_vertices(x.tolist());o.data.update();j+=N
    # Source textures already contain some lighting. Reduce harsh specular
    # without making the material unlit or removing genuine facial detail.
    mats={m for o in skin for m in o.data.materials if m}
    for m in mats:
        if not m.use_nodes:continue
        for node in m.node_tree.nodes:
            if node.type=="BSDF_PRINCIPLED":
                if not node.inputs["Roughness"].is_linked:node.inputs["Roughness"].default_value=max(.62,node.inputs["Roughness"].default_value)
                if not node.inputs["Specular IOR Level"].is_linked:node.inputs["Specular IOR Level"].default_value=min(.30,node.inputs["Specular IOR Level"].default_value)
    return {"skin_objects":len(skin),"shared_vertices":int(np.count_nonzero(count[inverse]>1)),"vertex_count":len(p),"geometry_modified":False,"material_mode":"PBR","roughness_floor":.62}
