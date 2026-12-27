"""Project detected render landmarks onto the exported anatomical GLB UV.

Run Blender 4.x:
blender -b --python-exit-code 1 -P project_face_uv_v4.py --
    candidate.glb render_landmarks.json uv_anchors.json

Landmarks MUST be detected from render_front_glb.py's 640x640 frontal
orthographic render of this exact GLB. Do not use portrait coordinates here.
Ray casting excludes hair by selecting ContinuousBody only. Ambiguous or
missed intersections fail closed; output is NOT an approved photo mapping.
"""
import bpy,sys,json,math
from pathlib import Path
from mathutils import Vector

def main():
    args=sys.argv[sys.argv.index('--')+1:]
    if len(args)!=3:raise ValueError("Expected GLB, render landmark JSON, output JSON")
    glb,points_path,out=map(Path,args)
    points=json.loads(points_path.read_text())
    if not isinstance(points,dict) or len(points)<3:
        raise ValueError("At least three render landmarks required")
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete(use_global=False)
    bpy.ops.import_scene.gltf(filepath=str(glb))
    bodies=[o for o in bpy.data.objects if o.type=='MESH' and o.name.startswith('ContinuousBody')]
    rigs=[o for o in bpy.data.objects if o.type=='ARMATURE']
    if len(bodies)!=1 or len(rigs)!=1:raise ValueError("Ambiguous body or rig")
    body=bodies[0];rig=rigs[0]
    layer=body.data.uv_layers.active
    if layer is None:raise ValueError("Body has no UV")
    eyes=[rig.matrix_world@rig.data.bones['eye.'+side].head_local for side in ('L','R')]
    center=(eyes[0]+eyes[1])/2
    ipd=(eyes[0]-eyes[1]).length
    if not .035<ipd<.085:raise ValueError("Unexpected eye spacing")
    scale=ipd*640/164
    target=center-Vector((0,0,scale*57/640))
    inv=body.matrix_world.inverted()
    uv_anchors={}
    evidence={}
    for name,point in points.items():
        if not isinstance(name,str) or len(point)!=2:
            raise ValueError("Invalid named render landmark")
        u,v=map(float,point)
        if not math.isfinite(u) or not math.isfinite(v) or not (0<=u<=1 and 0<=v<=1):
            raise ValueError("Render landmark outside image: "+name)
        # Matches render_front_glb.py's frontal, square orthographic camera.
        origin=Vector((target.x+(u-.5)*scale,target.y-2,target.z+(.5-v)*scale))
        direction=Vector((0,1,0))
        local_origin=inv@origin
        local_direction=(inv.to_3x3()@direction).normalized()
        hit,loc,normal,face_idx=body.ray_cast(local_origin,local_direction,distance=5)
        if not hit:raise ValueError("Landmark ray missed body: "+name)
        polygon=body.data.polygons[face_idx]
        loops=list(polygon.loop_indices)
        found=None
        # GLB body faces can be triangles or quads. Locate the triangle
        # containing the ray hit using Blender's barycentric transform.
        for j in range(1,len(loops)-1):
            ids=[loops[0],loops[j],loops[j+1]]
            verts=[body.data.vertices[body.data.loops[k].vertex_index].co for k in ids]
            normal_tri=(verts[1]-verts[0]).cross(verts[2]-verts[0])
            if normal_tri.length_squared<1e-18:continue
            # Area barycentric coordinates on the actual hit triangle.
            v0,v1,v2=verts
            edge0=v1-v0;edge1=v2-v0;delta=loc-v0
            aa=edge0.dot(edge0);ab=edge0.dot(edge1);bb=edge1.dot(edge1)
            da=delta.dot(edge0);db=delta.dot(edge1)
            denom=aa*bb-ab*ab
            if abs(denom)<1e-18:continue
            b=(bb*da-ab*db)/denom;c=(aa*db-ab*da)/denom;a=1-b-c
            if min(a,b,c)<-1e-4:continue
            uv=Vector((0.0,0.0))
            for loop_index,weight in zip(ids,(a,b,c)):
                uv += layer.data[loop_index].uv*weight
            found=(float(uv.x),float(uv.y));break
        if found is None:raise ValueError("No containing UV triangle for "+name)
        if not all(math.isfinite(t) and -.0001<=t<=1.0001 for t in found):
            raise ValueError("Invalid projected UV: "+name)
        uv_anchors[name]=list(found)
        evidence[name]={"polygon":int(face_idx),"ray_distance_m":float((body.matrix_world@loc-origin).length)}
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps({"uv_anchors":uv_anchors,"ray_evidence":evidence,
        "source_glb":glb.name,"approved":False,
        "method":"Front orthographic landmark raycast onto exported body mesh",
        "limitations":["Render landmarks must be from exact matching GLB/camera",
                       "Silhouette and occluded landmarks can hit wrong surface",
                       "Manual review of anatomical UV locations required"]},indent=2))
    print("Projected render landmarks to actual GLB UV; not approved")

if __name__=='__main__':main()
