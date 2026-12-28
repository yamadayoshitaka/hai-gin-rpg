#!/usr/bin/env python3
"""JSON-driven derived terrain GLB. +X east, +Z south; slope 0=N,90=E."""
import argparse,json,math
import numpy as np
import trimesh
from pathlib import Path
def build(c):
 if c.get("objectId")!="COMMON_TERRAIN_BASE_V2": raise ValueError("base ID")
 p=c["parameters"];g=c["geometry"];corners=g["corners"];env=c["environment"]
 w,d,t=map(float,(p["widthM"],p["depthM"],p["thicknessM"]))
 ang=float(p["slopeAngleDeg"]);az=math.radians(float(p["slopeDirectionDeg"]))
 nx=int(g.get("subdivisionsX",8));nz=int(g.get("subdivisionsZ",8))
 if min(w,d,t)<=0 or abs(ang)>=89 or not(1<=nx<=256 and 1<=nz<=256):raise ValueError("dimensions/angle")
 offsets=[float(corners[k]) for k in ("northWestHeightM","northEastHeightM","southWestHeightM","southEastHeightM")]
 origin=float(p["elevationM"])+float(p.get("heightOffsetM",0))
 verts=[]
 for j in range(nz+1):
  v=j/nz
  for i in range(nx+1):
   u=i/nx;x=(u-.5)*w;z=(v-.5)*d
   h=(1-u)*(1-v)*offsets[0]+u*(1-v)*offsets[1]+u*v*offsets[2]+(1-u)*v*offsets[3]
   verts.append([x,origin+math.tan(math.radians(ang))*(math.sin(az)*x-math.cos(az)*z)+h,z])
 top=np.asarray(verts,float)
 if not np.isfinite(top).all():raise ValueError("nonfinite")
 faces=[]
 for j in range(nz):
  for i in range(nx):
   q=j*(nx+1)+i;faces.extend([[q,q+nx+1,q+nx+2],[q,q+nx+2,q+1]])
 boundary=list(range(nx+1))+[j*(nx+1)+nx for j in range(1,nz+1)]+[nz*(nx+1)+i for i in range(nx-1,-1,-1)]+[j*(nx+1) for j in range(nz-1,0,-1)]
 exposure=g.get("exposedFaces",{})
 if exposure.get("generateSideWalls",True) and exposure.get("closeBottom",True):
  n=len(top);base=top[boundary].copy();base[:,1]=float(top[:,1].min())-t
  vertices=np.vstack((top,base,[[0,base[0,1],0]]));center=len(vertices)-1
  for k,a in enumerate(boundary):
   kn=(k+1)%len(boundary);b=boundary[kn]
   faces.extend([[a,b,n+kn],[a,n+kn,n+k],[center,n+k,n+kn]])
 else:vertices=top
 mesh=trimesh.Trimesh(vertices=vertices,faces=faces,process=False)
 rotation=float(p.get("rotationDeg",0))
 if rotation:mesh.apply_transform(trimesh.transformations.rotation_matrix(-math.radians(rotation),[0,1,0]))
 trimesh.repair.fix_normals(mesh)
 colors={"spring":[.26,.43,.20],"summer":[.19,.37,.14],"autumn":[.46,.32,.17],"winter":[.45,.43,.36]}
 color=np.array(colors[env.get("season","summer")],float)
 if env.get("weather") in ("rain","storm"):color*=.7
 if env.get("weather")=="snow":
  s=np.clip(float(env.get("snowCoverage",0)),0,1);color=color*(1-s)+np.array([.9,.92,.95])*s
 color*=1-.2*np.clip(float(env.get("wetness",0)),0,1)
 mesh.visual.vertex_colors=np.tile(np.uint8(np.r_[color,1]*255),(len(mesh.vertices),1))
 return mesh
if __name__=="__main__":
 ap=argparse.ArgumentParser();ap.add_argument("--config",required=True);ap.add_argument("--output",required=True);args=ap.parse_args()
 mesh=build(json.loads(Path(args.config).read_text(encoding="utf-8")));mesh.export(args.output,file_type="glb")
 print(json.dumps({"vertices":len(mesh.vertices),"faces":len(mesh.faces),"watertight":mesh.is_watertight}))
