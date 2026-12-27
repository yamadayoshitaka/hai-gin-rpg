"""Non-destructive terrain fixture geometry audit. No registry/2D writes or approvals."""
import bpy, json, math, os
from pathlib import Path
from mathutils import Vector
root=Path.cwd()
out=Path(os.environ.get("RUNNER_TEMP","/tmp"))/"dev2-terrain-geometry-qa"
out.mkdir(parents=True,exist_ok=True)
registry=json.loads((root/"dev2-modules/objects/registry.json").read_text())
ids=("NATURE_OAK_THICKET_BRANCHING_V2","FIELD_GUARDRAIL_HEWN_MODULAR_V2")
records=[]
def height(x,y): return 0.12*x+0.22*math.sin(x*0.6)+0.16*math.cos(y*0.8)
for ident in ids:
    item=next(v for v in registry["items"] if v["id"]==ident)
    assert item["approved"] is False and item["registrationReady"] is False
    for lod in ("near","mid","far"):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        src=root/item["candidateLodModels"][lod]["repoPath"]
        assert src.is_file()
        bpy.ops.import_scene.gltf(filepath=str(src))
        meshes=[o for o in bpy.context.scene.objects if o.type=="MESH"]
        assert meshes
        coords=[o.matrix_world@v.co for o in meshes for v in o.data.vertices]
        bounds={"min":[min(v[i] for v in coords) for i in range(3)],
                "max":[max(v[i] for v in coords) for i in range(3)]}
        triangles=sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons)
        # Original GLB coordinates are measured before any test-instance transform.
        ground_at_origin=height(0,0)
        clearance=bounds["min"][2]-ground_at_origin
        # Place each original mesh with its pivot on terrain, without editing GLB vertices.
        # Sample every vertex against local terrain; unlike minZ, this accounts for footprint slope.
        # A pivot-on-ground assumption is explicitly only a test hypothesis.
        # Multiple non-destructive placement probes on a sloped/undulating test surface.
        probes=[]
        for x,y in ((0,0),(2,0),(4,0),(0,2),(2,2),(4,2)):
            local_z=height(x,y)
            clearances=[v.z+local_z-height(v.x+x,v.y+y) for v in coords]
            probes.append({"xy":[x,y],"groundZ":round(local_z,5),
                           "rawMinZ":round(bounds["min"][2],5),
                           "unadjustedClearance":round(bounds["min"][2]-local_z,5),
                           "pivotOnGroundMinVertexClearance":round(min(clearances),5),
                           "pivotOnGroundMaxVertexClearance":round(max(clearances),5),
                           "penetratingVertexFraction":round(sum(z < -0.005 for z in clearances)/len(clearances),5)})
        records.append({"id":ident,"lod":lod,"source":str(src.relative_to(root)),
                        "bounds":bounds,"triangles":triangles,
                        "originGroundClearance":clearance,"placementProbes":probes,
                        "fixture":"synthetic sloped undulating heightfield; no canonical map",
                        "placementAssumption":"GLB pivot placed on local heightfield; no rotation; diagnostic only",
                        "curveConnectionVerified":False,"collisionVerified":False,
                        "visualReview":"PENDING","deviceVerified":False,"approved":False})
report={"results":records,"formalApproval":False,"placementAllowed":False,
        "realTerrainVerified":False,"devicePerformanceVerified":False,
        "note":"Numerical synthetic terrain diagnostics only. Not real 2D-map placement, connection/collision or visual/device approval."}
(out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False))
print("GEOMETRY_QA_ONLY",len(records))
