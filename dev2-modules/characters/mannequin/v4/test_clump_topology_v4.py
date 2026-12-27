"""Blender-side R2 topology and parameter regression on actual saved mannequin.
Run: blender -b mannequin.blend -P test_clump_topology_v4.py -- preset.json output.json
"""
import bpy,sys,json,hashlib,copy
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from hair_clumps_v4 import build_clumps,controls
from generate_v4 import mesh,bind
args=sys.argv[sys.argv.index('--')+1:]
cfg=json.loads(Path(args[0]).read_text())["hair"]
body=bpy.data.objects["ContinuousBody"];rig=next(o for o in bpy.data.objects if o.type=="ARMATURE")
for o in list(bpy.data.objects):
    if o.name.startswith("Hair_"):bpy.data.objects.remove(o,do_unlink=True)
def signature(obs):
    result={}
    for ob in obs:
        p=ob.data
        v=np.array([k.co[:] for k in p.vertices])
        bad=sum(q.area<=1e-12 or len(set(q.vertices))!=len(q.vertices) for q in p.polygons)
        if bad or not np.isfinite(v).all():raise ValueError("invalid "+ob.name)
        # Every clump uses the same polygon index order under shape variation.
        h=hashlib.sha256()
        for f in p.polygons:h.update(np.asarray(f.vertices,dtype=np.int32).tobytes())
        result[ob.name]={"verts":len(p.vertices),"faces":len(p.polygons),"connectivity":h.hexdigest(),"positions":v}
    return result
def build(c,lod):
    obs,stats=build_clumps(c,lod,body,rig,mesh,bind)
    sig=signature(obs)
    for o in obs:bpy.data.objects.remove(o,do_unlink=True)
    return sig,stats
primary,stats=build(cfg,0)
changed=copy.deepcopy(cfg);changed["clumps"].update({"part_offset":-.33,"part_width":.041,"length":.76,"wave":.74,"density":.86,"crown_lift":1.18})
changed["clump_regions"]["fringe_L"].update({"length":1.35,"sweep":-.13})
# Refit after altering actual skin cage using established head morph.
# Keep stable indices, alter head dimensions rather than hair bounding box.
keys=body.data.shape_keys.key_blocks
key=next(k for k in keys if k.name.startswith("head-scale-horiz") and k.name.endswith("__MAX"))
basis=np.array([p.co[:] for p in keys[0].data]);shift=np.array([p.co[:] for p in key.data])-basis
body.data.vertices.foreach_set("co",(basis+shift*.45).astype(np.float32).ravel());body.data.update()
variant,variation=build(changed,0)
assert set(primary)==set(variant)
max_change=0
for name in primary:
    a,b=primary[name],variant[name]
    assert all(a[k]==b[k] for k in ("verts","faces","connectivity")),name
    maximum=float(np.linalg.norm(a["positions"]-b["positions"],axis=1).max())
    assert maximum>.001,name
    max_change=max(max_change,maximum)
body.data.vertices.foreach_set("co",basis.astype(np.float32).ravel());body.data.update()
lods=[{"lod":0,"vertices":stats["vertices"],"faces":stats["faces"]}]
for lod in (1,2):
    _,s=build(cfg,lod);lods.append({"lod":lod,"vertices":s["vertices"],"faces":s["faces"]})
assert lods[0]["vertices"]>lods[1]["vertices"]>lods[2]["vertices"]
report={"stable_region_connectivity":True,"head_morph_applied":key.name,"max_changed_m":max_change,
        "hair_only_lod_sizes":lods,"baseline_coverage":stats["scalp_radial_coverage"],
        "variant_coverage":variation["scalp_radial_coverage"],"approved":False}
Path(args[1]).write_text(json.dumps(report,indent=2));print(json.dumps(report),flush=True)
