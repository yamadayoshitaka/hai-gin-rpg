"""Reproducible refit of an existing V4 R1 .blend, retaining its source UVs, bones and morphs.
Use only with unmodified verified R1 baseline. Full locked-asset generation is generate_v4.py.
blender -b mannequin_v4.blend -P refit_existing_v4_r2.py -- preset_r2.json output
"""
import bpy,sys,json,os
from pathlib import Path
args=sys.argv[sys.argv.index("--")+1:]
if len(args)!=2:raise ValueError("expected preset JSON and output directory")
out=Path(args[1]).resolve();out.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(Path(__file__).parent))
from generate_v4 import mesh, bind, glbinfo
from hair_clumps_v4 import build_clumps
from mathutils import Vector
import numpy as np
from face_micro_v4 import anchors, deform, audit, SCHEMA
from face_finish_v4 import apply as finish_face
from mathutils.bvhtree import BVHTree
cfg=json.loads(Path(args[0]).read_text())
rig=next(o for o in bpy.data.objects if o.type=='ARMATURE')
body=bpy.data.objects["ContinuousBody"]
# Make the test candidate a true anatomy/geometry edit (not an image retouch).
base=np.array([v.co[:] for v in body.data.vertices])
eyes=[rig.data.bones["eye."+side].head_local[:] for side in ("L","R")]
oral=np.concatenate([np.array([v.co[:] for v in bpy.data.objects[name].data.vertices]) for name in ("UpperTeeth","LowerTeeth")])
frame=anchors(base,eyes,oral.mean(0))
faces=[tuple(p.vertices) for p in body.data.polygons]
after=deform(base,frame,cfg["face_micro"])
report=audit(base,after,faces)
for key in SCHEMA:
    test=deform(base,frame,{key:1.})
    if np.max(np.abs(test-base))<1.e-6:raise ValueError("inactive face control "+key)
    audit(base,test,faces)
    audit(base,deform(base,frame,{key:-1.}),faces)
report["all_controls_nonzero_and_both_directions_safe"]=True
report["anchors"]={k:v.tolist() for k,v in frame["positions"].items()}
for obj in [body]+[o for o in bpy.data.objects if o.name.startswith(("Eyebrow_","Lashes_")) or o.name in ("UpperTeeth","LowerTeeth","Tongue")]:
    if obj.data.shape_keys:
        for key in obj.data.shape_keys.key_blocks:
            v=np.array([p.co[:] for p in key.data])
            key.data.foreach_set("co",deform(v,frame,cfg["face_micro"]).astype(np.float32).ravel())
        obj.data.vertices.foreach_set("co",np.array([p.co[:] for p in obj.data.shape_keys.key_blocks[0].data],dtype=np.float32).ravel())
    else:
        v=np.array([p.co[:] for p in obj.data.vertices])
        obj.data.vertices.foreach_set("co",deform(v,frame,cfg["face_micro"]).astype(np.float32).ravel())
    obj.data.update()
(out/"face_micro_audit.json").write_text(json.dumps(report,indent=2))
finish_face(cfg["face_finish"],bpy.data.materials["Skin_Atlas"],bpy.data.materials["Eye_PhotoTexture"],
            bpy.data.materials["Brow_Hair"],bpy.data.materials["Lash_Brow"])
for o in list(bpy.data.objects):
    if o.name.startswith("Hair_"):bpy.data.objects.remove(o,do_unlink=True)
objs,stats=build_clumps(cfg["hair"],0,body,rig,mesh,bind)
print("HAIR MEASURE",json.dumps(stats),flush=True)
(out/"hair_measurement.json").write_text(json.dumps(stats,indent=2))
cfg["reference_status"]="v4_r2_generic_clump_face_micro_candidate_unapproved"
cfg["experiment"]={"method":"actual scalp clumps and localized anatomical controls", "approved":False,"publicationAllowed":False}
(out/"preset.json").write_text(json.dumps(cfg,indent=2))
# Final technical validation before export.
for ob in objs:
    ob.data.update()
    bad=sum(p.area<=1e-12 or len(set(p.vertices))!=len(p.vertices) for p in ob.data.polygons)
    if bad:raise ValueError("degenerate hair "+ob.name+" "+str(bad))
p=(out/"mannequin_v4_r2_lod0.glb")
bpy.ops.export_scene.gltf(filepath=str(p),export_format="GLB",export_skins=True,export_animations=False,
 export_morph=True,export_morph_normal=False,export_morph_tangent=False,
 export_try_sparse_sk=True,export_try_omit_sparse_sk=True)
(out/"glb_report.json").write_text(json.dumps(glbinfo(p),indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str((out/"candidate.blend")))
