"""Blender-native mesh reconstruction from calibrated orthographic masks."""
import bpy
import numpy as np
from mathutils import Vector

def carve(masks, bounds, resolution=192):
    """Intersect calibrated silhouettes. Each view supplies a 2x4 world-to-pixel matrix."""
    axes = [np.linspace(a,b,resolution,dtype=np.float32) for a,b in bounds]
    # Slab-wise carving keeps memory bounded at higher sampling density.
    result=np.zeros((resolution,)*3,dtype=bool)
    for start in range(0,resolution,8):
        stop=min(start+8,resolution)
        grid=np.stack(np.meshgrid(axes[0][start:stop],axes[1],axes[2],indexing="ij"),axis=-1).reshape(-1,3)
        keep=np.ones(len(grid),dtype=bool)
        for mask,projection in masks:
            ids=np.flatnonzero(keep)
            uv=grid[ids]@projection[:,:3].T+projection[:,3]
            x,y=np.rint(uv).astype(np.int32).T
            valid=(x>=0)&(y>=0)&(x<mask.shape[1])&(y<mask.shape[0])
            hit=np.zeros(len(ids),dtype=bool)
            hit[valid]=mask[y[valid],x[valid]]>0
            keep[ids]=hit
        result[start:stop]=keep.reshape((stop-start,resolution,resolution))
    return result,axes

def surface(name, occupancy, axes):
    """Extract exposed voxel faces, weld shared corners and smooth conservatively."""
    # Extract a continuous isosurface from the measured volume instead of stair-step voxel faces.
    from scipy.ndimage import gaussian_filter
    from skimage.measure import marching_cubes
    from scipy.ndimage import binary_opening, binary_closing, binary_fill_holes, label
    from scipy.ndimage import generate_binary_structure, iterate_structure
    padded=np.pad(occupancy,5)
    if "head" in name.lower():
        kernel=iterate_structure(generate_binary_structure(3,1),2)
        padded=binary_closing(padded,structure=kernel)
        padded=binary_opening(padded,structure=kernel)
        padded=binary_fill_holes(padded)
        labels,n=label(padded)
        counts=np.bincount(labels.ravel()); counts[0]=0
        if not counts.max(): raise ValueError("Head repair removed all occupancy")
        padded=labels==counts.argmax()
    field=gaussian_filter(padded.astype(np.float32),sigma=1.35 if "head" in name.lower() else .8)
    step=np.array([float(a[1]-a[0]) for a in axes])
    vertices,faces,_,_=marching_cubes(field,level=.5,spacing=tuple(step),allow_degenerate=False)
    vertices+=np.array([float(a[0]) for a in axes])-5*step
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices.tolist(),[],faces.tolist())
    mesh.update()
    import bmesh
    bm=bmesh.new(); bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    bm.to_mesh(mesh); bm.free()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    for poly in mesh.polygons: poly.use_smooth=True
    return obj

def voxel_surface(name, occupancy, axes):
    vertices, faces, lookup = [], [], {}
    directions = [
        ((-1,0,0),[(0,0,0),(0,0,1),(0,1,1),(0,1,0)]),
        ((1,0,0),[(1,0,0),(1,1,0),(1,1,1),(1,0,1)]),
        ((0,-1,0),[(0,0,0),(1,0,0),(1,0,1),(0,0,1)]),
        ((0,1,0),[(0,1,0),(0,1,1),(1,1,1),(1,1,0)]),
        ((0,0,-1),[(0,0,0),(0,1,0),(1,1,0),(1,0,0)]),
        ((0,0,1),[(0,0,1),(1,0,1),(1,1,1),(0,1,1)])]
    step = [float(a[1]-a[0]) for a in axes]
    padded=np.pad(occupancy,1,constant_values=False)
    for delta,corners in directions:
        neighbor=padded[tuple(slice(1+d,1+d+n) for d,n in zip(delta,occupancy.shape))]
        for p in np.argwhere(occupancy & ~neighbor):
            face=[]
            for c in corners:
                key=tuple(p+c)
                if key not in lookup:
                    lookup[key]=len(vertices)
                    vertices.append(tuple(float(axes[i][0])+(key[i]-.5)*step[i] for i in range(3)))
                face.append(lookup[key])
            faces.append(face)
    if not faces:
        raise ValueError("Empty visual hull: "+name)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    for poly in mesh.polygons:
        poly.use_smooth=True
    return obj

def ribbon(name, left, right, thickness):
    if len(left)!=len(right) or len(left)<3 or thickness<=0:
        raise ValueError("Invalid measured hair bundle")
    vertices=[tuple(v) for pair in zip(left,right) for v in pair]
    faces=[(2*i,2*i+1,2*i+3,2*i+2) for i in range(len(left)-1)]
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(vertices,[],faces)
    mesh.update()
    obj=bpy.data.objects.new(name,mesh)
    bpy.context.collection.objects.link(obj)
    uv=mesh.uv_layers.new(name="BundleUV")
    for poly in mesh.polygons:
        for li in poly.loop_indices:
            vi=mesh.loops[li].vertex_index
            uv.data[li].uv=(vi%2,(vi//2)/(len(left)-1))
        poly.use_smooth=True
    mod=obj.modifiers.new("Measured thickness","SOLIDIFY")
    mod.thickness=thickness
    return obj
