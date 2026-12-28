#!/usr/bin/env python3
"""Export a 4m terrain base GLB with an arbitrary slope angle.
Usage: python build-variable-terrain-base.py --angle 22.5 --output terrain.glb
Angles 0..89 degrees are walkable/slope candidates; 90 is a vertical cliff wall.
Geometry is source-only, without a baked texture or vegetation.
"""
import argparse
import math
import numpy as np
import trimesh

def build(angle_deg, azimuth_deg=0.0, size=4.0, thickness=4.0):
    if not (0 <= angle_deg <= 90):
        raise ValueError("angle must be in [0,90]")
    if size <= 0 or thickness <= 0:
        raise ValueError("positive dimensions required")
    a=math.radians(azimuth_deg)
    if angle_deg == 90:
        # Vertical cliff is a separate solid wall, not an infinite-height slope.
        wall_height=size
        normal=np.array([math.cos(a),0,math.sin(a)])
        tangent=np.array([-math.sin(a),0,math.cos(a)])
        center=np.array([size/2,0,size/2])
        corners=[]
        for y in (0,wall_height):
            for sign in (-1,1):
                p=center+sign*tangent*size/2
                corners.append([p[0],y,p[2]])
        v=np.array(corners,dtype=float)
        # make a thin manifold wall for collision
        mesh=trimesh.creation.box(extents=[size,wall_height,0.1])
        mesh.apply_translation([0,wall_height/2,0])
        mesh.apply_transform(trimesh.transformations.rotation_matrix(-a,[0,1,0]))
        mesh.apply_translation([size/2,0,size/2])
        return mesh
    gradient=math.tan(math.radians(angle_deg))
    def h(x,z): return gradient*(math.cos(a)*(x-size/2)+math.sin(a)*(z-size/2))
    corners=[(0,0),(size,0),(size,size),(0,size)]
    top=np.array([[x,h(x,z),z] for x,z in corners],float)
    bottom=np.array([[x,min(top[:,1])-thickness,z] for x,z in corners],float)
    vertices=np.vstack((top,bottom))
    faces=np.array([[0,3,2],[0,2,1],[4,5,6],[4,6,7],
                    [0,1,5],[0,5,4],[1,2,6],[1,6,5],
                    [2,3,7],[2,7,6],[3,0,4],[3,4,7]],int)
    mesh=trimesh.Trimesh(vertices=vertices,faces=faces,process=False)
    trimesh.repair.fix_normals(mesh)
    return mesh

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--angle',type=float,default=0)
    p.add_argument('--azimuth',type=float,default=0)
    p.add_argument('--output',required=True)
    args=p.parse_args()
    mesh=build(args.angle,args.azimuth)
    if not mesh.is_watertight: raise RuntimeError("terrain base must be watertight")
    mesh.export(args.output,file_type='glb')
    print(args.output,mesh.vertices.shape[0],mesh.faces.shape[0])

if __name__=='__main__': main()
