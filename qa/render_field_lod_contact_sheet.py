#!/usr/bin/env python3
"""Generate dependency-free orthographic SVG contact sheet from unapproved GLBs."""
import json,math,pathlib,struct,sys,html
root=pathlib.Path(sys.argv[1])
manifest=json.loads((root/"manifest.json").read_text())
panels=[]
for key,variants in manifest["lods"].items():
 for lod in ("near","mid","far"):
  entry=variants[lod];raw=(root/entry["glb"]).read_bytes()
  n,kind=struct.unpack_from("<I4s",raw,12)
  doc=json.loads(raw[20:20+n]);binary_offset=20+n+8
  verts=[]
  for primitive in doc["meshes"][0]["primitives"]:
   accessor=doc["accessors"][primitive["attributes"]["POSITION"]]
   view=doc["bufferViews"][accessor["bufferView"]]
   off=binary_offset+view.get("byteOffset",0)+accessor.get("byteOffset",0)
   stride=view.get("byteStride",12)
   for i in range(accessor["count"]):
    verts.append(struct.unpack_from("<fff",raw,off+i*stride))
  xs=[v[0] for v in verts];ys=[v[1] for v in verts]
  lo=min(xs);hi=max(xs);bottom=min(ys);top=max(ys)
  scale=min(125/max(hi-lo,.01),135/max(top-bottom,.01))
  cx=(lo+hi)/2;cy=(bottom+top)/2
  pts=[(160+(x-cx)*scale,92-(y-cy)*scale) for x,y,z in verts]
  lines=[]
  for primitive in doc["meshes"][0]["primitives"]:
   a=doc["accessors"][primitive["indices"]];v=doc["bufferViews"][a["bufferView"]]
   off=binary_offset+v.get("byteOffset",0)+a.get("byteOffset",0)
   fmt="I" if a["componentType"]==5125 else "H"
   indices=struct.unpack_from("<"+fmt*a["count"],raw,off)
   # Accessors in this generator share one position buffer; indices are global.
   for i in range(0,len(indices),3):
    tri=[pts[j] for j in indices[i:i+3]]
    coords=" ".join(f"{x:.1f},{y:.1f}" for x,y in tri)
    lines.append(f'<polygon points="{coords}" fill="none" stroke="#526b63" stroke-width=".45"/>')
  panels.append((key,lod,entry["triangleCount"],"".join(lines)))
svg=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 900">','<rect width="960" height="900" fill="#f5f7f5"/>']
for i,(key,lod,count,polygons) in enumerate(panels):
 x=(i%3)*320;y=(i//3)*180
 svg.append(f'<g transform="translate({x} {y})"><rect x="6" y="6" width="308" height="168" rx="8" fill="white" stroke="#d8ded9"/><text x="16" y="23" font-size="12" fill="#263c30">{html.escape(key)} / {lod} / {count} tris</text><g transform="translate(0 24)">{polygons}</g></g>')
svg.append('</svg>')
(root/"field-lod-contact-sheet.svg").write_text("".join(svg))
print("PASS: 15 LOD SVG orthographic wireframe panels generated")
