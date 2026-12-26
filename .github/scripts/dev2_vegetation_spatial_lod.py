"""Research-only spatial component LOD for vegetation; no object registration."""
import argparse
import bpy
import bmesh
import json
import math
import struct
import sys
from pathlib import Path
from mathutils import Vector

def tris(obj):
    obj.data.calc_loop_triangles()
    return len(obj.data.loop_triangles)

def remove(obj):
    data=obj.data
    bpy.data.objects.remove(obj,do_unlink=True)
    if data.users==0:bpy.data.meshes.remove(data)

def normalized(src):
    mesh=src.data.copy()
    mesh.transform(src.matrix_world)
    coords=[v.co for v in mesh.vertices]
    lo=Vector(tuple(min(v[i] for v in coords) for i in range(3)))
    hi=Vector(tuple(max(v[i] for v in coords) for i in range(3)))
    pivot=Vector(((lo.x+hi.x)/2,(lo.y+hi.y)/2,lo.z))
    for v in mesh.vertices:v.co-=pivot
    obj=bpy.data.objects.new(src.name+"-individual",mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj,hi-lo

def decimate(obj,target):
    # Blender's decimate ratio is approximate; retry against the actual triangle count.
    # Never silently approve a model with an unmet triangle budget.
    for attempt in range(5):
        actual=tris(obj)
        if actual<=target:return
        # COLLAPSE cannot reduce an isolated triangle or two-triangle island.
        # Avoid repeated Blender modifier warnings; the strict caller still
        # rejects an over-budget result rather than silently deleting leaves.
        if actual<=3:return actual
        # Decimate COLLAPSE cannot remove certain disconnected UV islands;
        # use the non-destructive Blender modifier first, then fail closed.
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True);bpy.context.view_layer.objects.active=obj
        mod=obj.modifiers.new("Opaque structural reduction","DECIMATE")
        mod.ratio=max(0.0001,min(0.98,(target/max(1,actual))*(0.94 if attempt else 0.98)))
        bpy.ops.object.modifier_apply(modifier=mod.name)
    # Return actual geometry size: foliage budget can absorb non-collapsible structural faces.
    # Total exported triangles remain a hard failure gate in the workflow audit.
    return tris(obj)

def prune_disconnected_structure(obj,target):
    """Research fallback: preserve the largest connected trunk/branches, prune small
    disconnected twigs. Keeps existing UV/material loops; never grants approval."""
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    unseen=set(bm.verts)
    components=[]
    while unseen:
        seed=unseen.pop()
        stack=[seed]
        verts=[seed]
        while stack:
            v=stack.pop()
            for e in v.link_edges:
                n=e.other_vert(v)
                if n in unseen:
                    unseen.remove(n)
                    stack.append(n)
                    verts.append(n)
        faces={face for v in verts for face in v.link_faces}
        if faces:
            components.append((len(faces),verts))
    components.sort(key=lambda item:-item[0])
    spent=0
    keep=set()
    for cost,verts in components:
        if spent+cost<=target:
            keep.update(verts)
            spent+=cost
    if not keep:
        bm.free()
        raise RuntimeError("STRUCTURE_PRUNING_NO_GEOMETRY")
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in keep],context="VERTS")
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    if tris(obj)>target:
        raise RuntimeError(f"STRUCTURE_PRUNING_OVER_BUDGET: {tris(obj)} > {target}")
    return {"sourceStructuralComponents":len(components),"retainedStructuralTriangles":tris(obj)}


def trim_foliage_islands(obj,target):
    """Last-resort strict budget fallback: remove the smallest connected leaf
    components, retaining their original UV/material data on survivors.
    This is deliberately a research-only candidate subject to image gates."""
    bm=bmesh.new();bm.from_mesh(obj.data)
    unseen=set(bm.verts);components=[]
    while unseen:
        seed=unseen.pop();stack=[seed];verts=[seed]
        while stack:
            v=stack.pop()
            for e in v.link_edges:
                n=e.other_vert(v)
                if n in unseen:
                    unseen.remove(n);stack.append(n);verts.append(n)
        faces={face for v in verts for face in v.link_faces}
        if faces:
            xs=[v.co.x for v in verts];ys=[v.co.y for v in verts];zs=[v.co.z for v in verts]
            coverage=max((max(xs)-min(xs))*(max(zs)-min(zs)),(max(ys)-min(ys))*(max(zs)-min(zs)))
            triangle_cost=sum(max(1,len(face.verts)-2) for face in faces)
            components.append((coverage/max(1,triangle_cost),triangle_cost,verts))
    total=sum(cost for _,cost,_ in components)
    removed=0
    delete=[]
    for _,cost,verts in sorted(components,key=lambda x:(x[0],x[1])):
        if total<=target:break
        total-=cost;removed+=1;delete.extend(verts)
    if delete:
        bmesh.ops.delete(bm,geom=delete,context="VERTS")
        bm.to_mesh(obj.data);obj.data.update()
    bm.free()
    return {"removedFoliageIslands":removed,"remainingTriangles":tris(obj)}

def trim_foliage_spatially(obj,target,span):
    """Retain geographically distributed leaf islands rather than only large patches.

    The source mesh/UV/material coordinates of surviving components are untouched.
    This is a research fallback, never a substitute for rendered-image approval.
    """
    bm=bmesh.new();bm.from_mesh(obj.data)
    unseen=set(bm.verts);components=[]
    while unseen:
        seed=unseen.pop();stack=[seed];vertices=[seed]
        while stack:
            v=stack.pop()
            for edge in v.link_edges:
                other=edge.other_vert(v)
                if other in unseen:
                    unseen.remove(other);stack.append(other);vertices.append(other)
        faces={f for v in vertices for f in v.link_faces}
        if not faces:continue
        cost=sum(max(1,len(f.verts)-2) for f in faces)
        center=sum((v.co for v in vertices),Vector())/len(vertices)
        cell=tuple(min(7,max(0,int((center[i]/max(span[i],1e-6)+0.5)*8))) for i in range(2))+(min(7,max(0,int(center.z/max(span.z,1e-6)*8))),)
        components.append({"verts":vertices,"cost":cost,"cell":cell})
    # First distribute the budget across cells; within each cell prefer smaller
    # original islands so a single huge branch cannot consume all canopy budget.
    cells={}
    for item in components:cells.setdefault(item["cell"],[]).append(item)
    for group in cells.values():group.sort(key=lambda x:x["cost"])
    ordered=[];depth=0
    while any(len(group)>depth for group in cells.values()):
        for cell in sorted(cells):
            group=cells[cell]
            if depth<len(group):ordered.append(group[depth])
        depth+=1
    retained=[];spent=0
    for item in ordered:
        if spent+item["cost"]<=target:
            retained.append(item);spent+=item["cost"]
    if not retained:
        bm.free()
        raise RuntimeError("SPATIAL_FOLIAGE_NO_RETAINED_GEOMETRY")
    keep={v for item in retained for v in item["verts"]}
    bmesh.ops.delete(bm,geom=[v for v in bm.verts if v not in keep],context="VERTS")
    bm.to_mesh(obj.data);bm.free();obj.data.update()
    return {"spatialCellsRepresented":len({item["cell"] for item in retained}),
            "sourceSpatialCells":len(cells),"retainedIslands":len(retained),
            "remainingTriangles":tris(obj)}

def expand_foliage_islands(obj,scale,span):
    """Experimental canopy-density compensation for distant LODs.

    Expand each retained disconnected leaf patch around its own centroid, not
    the tree origin. UV coordinates and material assignments are unchanged.
    Geometry remains unapproved until actual render review.
    """
    if scale<=1.0:return 0
    bm=bmesh.new();bm.from_mesh(obj.data)
    unseen=set(bm.verts);expanded=0
    while unseen:
        seed=unseen.pop();stack=[seed];group=[seed]
        while stack:
            v=stack.pop()
            for edge in v.link_edges:
                n=edge.other_vert(v)
                if n in unseen:
                    unseen.remove(n);stack.append(n);group.append(n)
        if len(group)<3:continue
        center=sum((v.co for v in group),Vector())/len(group)
        # Bound the expansion of each patch to avoid turning tiny leaves into
        # giant opaque planes or distorting the whole connected canopy.
        extent=max((v.co-center).length for v in group)
        if extent>max(span)*0.16:continue
        for v in group:
            v.co=center+(v.co-center)*scale
        expanded+=1
    if expanded:
        bm.to_mesh(obj.data);obj.data.update()
    bm.free()
    return expanded

# Research-only, measured from Run 51942544076 front/rear silhouette audits.
# Asset-specific corrections are deliberately not treated as quality approval.
CANOPY_SCALE_RESEARCH={
    "island_tree_01":{0:{1:1.35*1.096*1.078,2:1.65*1.286*1.084}},
    "fir_sapling":{
        # Measured Run 51947681987 LOD2 front/rear silhouette ratios:
        # 0=0.340/0.408, 1=0.3694/0.4509, 2=0.4119/0.4967.
        # Apply bounded sqrt(area ratio) feedback without changing the 0.55 gate.
        0:{1:1.35*1.024,2:1.65*1.034*1.272*1.10},
        1:{1:1.35*1.022,2:1.65*1.035*1.220*1.086},
        2:{1:1.35,2:1.65*1.095*1.156*1.06},
    },
    "didelta_spinosa":{
        0:{1:1.35*1.254,2:1.65*1.186},
        1:{1:1.35*1.235,2:1.65*1.165},
        2:{1:1.35,2:1.65*0.972},
    },
}

def foliage_card_feasibility(obj):
    """Inspect source texture/alpha/UV provenance before any card generation.

    A flattened quad without a valid alpha texture would create opaque slabs.
    Therefore this diagnostic never creates or approves geometry.
    """
    uv_layers=len(obj.data.uv_layers)
    materials=[]
    for material in obj.data.materials:
        if material is None:continue
        images=set()
        alpha_links=[]
        if material.use_nodes and material.node_tree:
            for node in material.node_tree.nodes:
                if node.type=="TEX_IMAGE" and node.image:
                    images.add(node.image.name)
            for node in material.node_tree.nodes:
                if node.type=="BSDF_PRINCIPLED":
                    alpha_links.extend(link.from_node.name for link in node.inputs["Alpha"].links)
        materials.append({"name":material.name,"blendMethod":getattr(material,"surface_render_method",getattr(material,"blend_method","UNKNOWN")),"imageTextures":sorted(images),"alphaLinkedFrom":alpha_links})
    for record in materials:
        record["alphaInputConnected"] = bool(record["alphaLinkedFrom"])
        record["textureChannels"] = {name: int(bpy.data.images[name].channels) for name in record["imageTextures"] if name in bpy.data.images}
        record["alphaMaskValidated"] = False
        record["alphaPixelSamples"] = []
        for name in record["imageTextures"]:
            img = bpy.data.images.get(name)
            if img is None or img.channels != 4:
                continue
            try:
                width, height = img.size
                # Read only a bounded sample; RGBA alone does not prove transparency.
                total = width * height
                step = max(1, total // 4096)
                samples = [float(img.pixels[4 * i + 3]) for i in range(0, total, step)][:4096]
                record["alphaPixelSamples"].append({
                    "image": name, "sampleCount": len(samples),
                    "min": round(min(samples), 5), "max": round(max(samples), 5),
                    "transparentFraction": round(sum(a < 0.95 for a in samples) / len(samples), 5),
                    "diagnosticOnly": True
                })
            except (RuntimeError, ValueError, IndexError, ZeroDivisionError) as exc:
                record["alphaPixelSamples"].append({"image": name, "error": str(exc), "diagnosticOnly": True})
    return {"uvLayers":uv_layers,"materials":materials,"cardGenerationPermitted":False,"reason":"alpha pixels, UV correspondence and multi-view render must be validated"}

def simplify_leaf_surfaces(obj):
    """Reduce redundant coplanar leaf triangles before any canopy-wide collapse.

    Unlike spatial island deletion, planar dissolve preserves the geographic
    distribution of original leaf patches. All outcomes remain unapproved.
    """
    before=tris(obj)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active=obj
    mod=obj.modifiers.new("Leaf patch planar simplification","DECIMATE")
    mod.decimate_type="DISSOLVE"
    mod.angle_limit=math.radians(1)
    mod.delimit={"MATERIAL","UV","SHARP"}
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return {"before":before,"after":tris(obj)}

def clustered_foliage_lod(foliage, object_from, target):
    """Adaptive canopy clustering with a hard exported triangle budget.

    Coarsen neighboring cells when independent UV islands have an irreducible
    per-cluster floor. Never drop canopy cells or claim visual approval.
    """
    if target < 2:
        raise RuntimeError(f"CLUSTER_BUDGET_TOO_SMALL: {target}")
    feasibility = clustered_foliage_budget_diagnostic(foliage, target)
    print("LOD_CLUSTER_BUDGET_DIAGNOSTIC",
          json.dumps(feasibility, sort_keys=True), flush=True)
    if not feasibility["anyMinimumFeasible"]:
        raise RuntimeError(
            f"CLUSTER_MINIMUM_BUDGET_INFEASIBLE: target={target} "
            f"bestFloor={min(x['minimumTriangles'] for x in feasibility['levels'])}"
        )
    last_failure = None
    for factor in (1, 2, 4, 8, 16, 32):
        groups = {}
        for part in foliage:
            cell = tuple(c // factor for c in part["cell"])
            groups.setdefault(cell, []).append(part)
        clusters = sorted(groups.items())
        weights = [sum(p["cost"] for p in parts) for _, parts in clusters]
        minimum = [min(2, w) for w in weights]
        if sum(minimum) > target:
            last_failure = f"CLUSTER_BUDGET_INFEASIBLE: {sum(minimum)}>{target} factor={factor}"
            continue
        allowance = target - sum(minimum)
        total = max(1, sum(weights))
        fractions = [allowance * w / total for w in weights]
        extras = [int(v) for v in fractions]
        remainder = allowance - sum(extras)
        for i in sorted(range(len(clusters)),
                        key=lambda i: (-(fractions[i] - extras[i]), i))[:remainder]:
            extras[i] += 1
        objects = []
        cluster_object_names = []
        details = []
        total_actual = target + 1
        joined_successfully = False
        try:
            for i, (cell, parts) in enumerate(clusters):
                obj = object_from(parts, f"foliage-cluster-{factor}-{i}")
                objects.append(obj)
                cluster_object_names.append(obj.name)
                limit = minimum[i] + extras[i]
                before = tris(obj)
                if before > limit:
                    simplify_leaf_surfaces(obj)
                    if tris(obj) > limit:
                        decimate(obj, limit)
                actual = tris(obj)
                details.append({"cell": list(cell), "before": before,
                                "after": actual, "target": limit,
                                "budgetDelta": actual-limit,
                                "coarseningFactor": factor})
            total_actual = sum(item["after"] for item in details)
            if total_actual > target:
                for i in sorted(range(len(objects)),
                                key=lambda i: -details[i]["after"]):
                    excess = total_actual - target
                    if excess <= 0:
                        break
                    obj = objects[i]
                    current = tris(obj)
                    if current <= 2:
                        continue
                    decimate(obj, max(2, current-excess))
                    reduced = tris(obj)
                    total_actual -= current-reduced
                    details[i]["after"] = reduced
                    details[i]["budgetDelta"] = reduced-details[i]["target"]
            if total_actual <= target:
                bpy.ops.object.select_all(action="DESELECT")
                for obj in objects:
                    obj.select_set(True)
                bpy.context.view_layer.objects.active = objects[0]
                bpy.ops.object.join()
                joined_successfully = True
                return bpy.context.view_layer.objects.active, details
            last_failure = (f"CLUSTER_GLOBAL_BUDGET_UNMET: "
                            f"{total_actual}>{target} factor={factor}")
        finally:
            # On success the join consumes the other objects. On failure
            # remove all temporary geometry before trying a coarser grouping.
            if not joined_successfully:
                for name in cluster_object_names:
                    live = bpy.data.objects.get(name)
                    if live is not None:
                        remove(live)
    raise RuntimeError(last_failure or "CLUSTER_NO_FEASIBLE_GROUPING")

def clustered_foliage_budget_diagnostic(foliage, target):
    """Compute coarsening feasibility without constructing Blender meshes."""
    if target < 2:
        return {"feasible": False, "anyMinimumFeasible": False,
                "levels": [], "target": target,
                "reason": "CLUSTER_BUDGET_TOO_SMALL"}
    levels = []
    for factor in (1, 2, 4, 8, 16, 32):
        groups = {}
        for part in foliage:
            cell = tuple(c // factor for c in part["cell"])
            groups.setdefault(cell, []).append(part)
        floor = sum(min(2, sum(p["cost"] for p in parts))
                    for parts in groups.values())
        levels.append({"factor": factor, "clusters": len(groups),
                       "minimumTriangles": floor,
                       "minimumFeasible": floor <= target})
    feasible = any(x["minimumFeasible"] for x in levels)
    return {"target": target, "levels": levels,
            "feasible": feasible, "anyMinimumFeasible": feasible}

def canopy_occupancy(obj, span, divisions=8):
    """Measure occupied 3D canopy cells without inferring approval from triangles."""
    occupied=set()
    for v in obj.data.vertices:
        co=v.co
        occupied.add(tuple(min(divisions-1,max(0,int(
            ((co[i]/max(span[i],1e-6)+0.5) if i<2 else
             co.z/max(span.z,1e-6))*divisions)))
            for i in range(3)))
    return occupied

def spatial_lod(original,budget,span,level=0,canopy_scale_override=None):
    bm=bmesh.new();bm.from_mesh(original.data)
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=max(max(span)*1e-8,1e-10))
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bm.verts.ensure_lookup_table();bm.verts.index_update()
    unseen=set(bm.verts); parts=[]
    while unseen:
        seed=unseen.pop();stack=[seed];vertices=[seed]
        while stack:
            v=stack.pop()
            for edge in v.link_edges:
                n=edge.other_vert(v)
                if n in unseen:
                    unseen.remove(n);stack.append(n);vertices.append(n)
        faces={f for v in vertices for f in v.link_faces}
        if not faces:continue
        center=sum((v.co for v in vertices),Vector())/len(vertices)
        height=max(v.co.z for v in vertices)-min(v.co.z for v in vertices)
        materials={original.data.materials[f.material_index].name.lower() for f in faces if f.material_index<len(original.data.materials) and original.data.materials[f.material_index]}
        wood=bool(materials) and all(any(k in name for k in ("branch","bark","trunk","wood")) and not any(k in name for k in ("twig","leaf","leaves")) for name in materials)
        # Tall connected foliage is still foliage; height alone is not wood.
        # Treat unlabelled tall components as foliage to avoid collapsing canopy
        # through the aggressive structural decimator.
        structure=wood
        cell=tuple(int(math.floor(center[i]/max(span[i],1e-6)*16)) for i in range(3))
        # Projected leaf area per triangle favors visible canopy coverage rather than
        # arbitrarily large disconnected fragments. Geometry is still unapproved.
        xs=[v.co.x for v in vertices];ys=[v.co.y for v in vertices];zs=[v.co.z for v in vertices]
        footprint=max(max(xs)-min(xs),1e-6)*max(max(zs)-min(zs),1e-6)
        sideprint=max(max(ys)-min(ys),1e-6)*max(max(zs)-min(zs),1e-6)
        coverage_score=max(footprint,sideprint)/max(1,len(faces))
        parts.append({"faces":faces,"vertices":vertices,"cost":len(faces),"structure":structure,"center":tuple(center),"cell":cell,"first":min(v.index for v in vertices),"coverageScore":coverage_score})
    # Keep large structural pieces separate from leaf patches. Preserve UVs and material slots.
    structure=[p for p in parts if p["structure"]]
    foliage=[p for p in parts if not p["structure"]]
    wood_target=min(sum(p["cost"] for p in structure), max(1,int(budget*(0.18,0.14,0.10)[level]))) if foliage else budget
    leaf_target=budget-wood_target if structure else budget
    if not foliage: leaf_target=0
    def object_from(subset,name):
        if not subset:return None
        # Build only selected connected components. Copying and deleting the
        # entire source bmesh for every canopy cell is O(cells * source mesh)
        # and caused prohibitively long multi-individual CI runs.
        copy=bmesh.new()
        vertices={v for p in subset for v in p["vertices"]}
        faces={face for p in subset for face in p["faces"]}
        vmap={v:copy.verts.new(v.co) for v in vertices}
        uv_source=bm.loops.layers.uv.keys()
        uv_pairs=[(bm.loops.layers.uv.get(key),copy.loops.layers.uv.new(key))
                  for key in uv_source]
        for face in faces:
            new_face=copy.faces.new([vmap[v] for v in face.verts])
            new_face.material_index=face.material_index
            new_face.smooth=face.smooth
            for old_loop,new_loop in zip(face.loops,new_face.loops):
                for src_uv,dst_uv in uv_pairs:
                    new_loop[dst_uv].uv=old_loop[src_uv].uv
        mesh=bpy.data.meshes.new(name+"-mesh")
        copy.to_mesh(mesh);copy.free();mesh.update()
        for material in original.data.materials:
            mesh.materials.append(material)
        obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
        return obj
    wood=object_from(structure,"structural")
    structural_pruning=None
    if wood:
        decimate(wood,wood_target)
        if tris(wood)>wood_target:
            structural_pruning=prune_disconnected_structure(wood,wood_target)
    actual_wood=tris(wood) if wood else 0
    if actual_wood>=budget and foliage:
        raise RuntimeError(f"STRUCTURE_EXHAUSTS_TOTAL_BUDGET: {actual_wood} >= {budget}; cannot retain canopy")
    # When disconnected bark/branches resist collapse, reclaim triangle allowance
    # from foliage rather than failing a feasible total budget. Never exceed budget.
    actual_leaf_budget=max(0,budget-actual_wood)
    # Preserve the full spatial distribution of the canopy. Dropping entire
    # connected foliage islands removed most of the tree silhouette, even at LOD0.
    # Decimate a single full-canopy mesh instead: this retains source UV/material
    # layers and allows the reducer to distribute the triangle budget globally.
    # This is a research candidate only; rendered-image quality gates still apply.
    cluster_details=[]
    if level>0 and foliage and actual_leaf_budget>0:
        leaves,cluster_details=clustered_foliage_lod(
            foliage,object_from,actual_leaf_budget)
        leaf_surface_reduction=None
    else:
        leaves=object_from(foliage,"full-canopy-decimated-foliage")
        leaf_surface_reduction=simplify_leaf_surfaces(leaves) if leaves else None
    spatial_trim=None
    # Rejected by Run 51944982824: pre-trimming dropped most canopy cells
    # (didelta part0 LOD2 retained 25/158; front coverage only 0.1151).
    # Do not prune source leaf islands before decimation.
    if leaves and actual_leaf_budget>0:
        decimate(leaves,actual_leaf_budget)
        # Blender decimate can stall a few faces above a strict budget.
        # Retry on the remaining geometry with a small target margin; do not
        # discard entire canopy islands or relax the hard exported budget.
        if tris(leaves)>actual_leaf_budget:
            decimate(leaves,max(1,int(actual_leaf_budget*0.97)))
    if leaves and actual_leaf_budget>0 and tris(leaves)>actual_leaf_budget:
        # Disconnected leaf islands can block COLLAPSE decimation. A planar
        # modifier dissolves coplanar faces while retaining existing material
        # and UV layers; its output still faces the same hard quality gates.
        bpy.ops.object.select_all(action="DESELECT")
        leaves.select_set(True);bpy.context.view_layer.objects.active=leaves
        planar=leaves.modifiers.new("Research coplanar reduction","DECIMATE")
        planar.decimate_type="DISSOLVE"
        planar.angle_limit=math.radians(2)
        bpy.ops.object.modifier_apply(modifier=planar.name)
        if tris(leaves)>actual_leaf_budget:
            decimate(leaves,actual_leaf_budget)
        if tris(leaves)>actual_leaf_budget:
            # Do not destroy whole canopy islands to satisfy triangle budgets.
            # The spatial fallback failed silhouette audits for three assets.
            raise RuntimeError(
                f"CANOPY_PRESERVATION_BUDGET_CONFLICT: {tris(leaves)} > {actual_leaf_budget}"
            )
    if leaves and (actual_leaf_budget==0 or tris(leaves)>actual_leaf_budget):
        # Never publish an over-budget candidate; fail explicitly instead.
        raise RuntimeError(f"FOLIAGE_BUDGET_UNMET: {tris(leaves)} > {actual_leaf_budget}")
    retained_leaf_triangles=tris(leaves) if leaves else 0
    # Record canopy volume preservation independently of 2D silhouette.
    # Compare foliage to foliage, not foliage to the combined trunk+canopy.
    # The latter incorrectly penalizes every LOD for legitimate wood removal.
    source_canopy=object_from(foliage,"source-canopy-occupancy")
    source_cells=canopy_occupancy(source_canopy,span) if source_canopy else set()
    if source_canopy:remove(source_canopy)
    reduced_cells=canopy_occupancy(leaves,span) if leaves else set()
    canopy_cell_ratio=len(source_cells & reduced_cells)/max(1,len(source_cells))
    if level>0 and canopy_cell_ratio<0.55:
        raise RuntimeError(
            f"CANOPY_3D_OCCUPANCY_REGRESSION: {canopy_cell_ratio:.4f} < 0.55"
        )
    # Preserve source UVs while testing increased projected leaf coverage at
    # LOD1/2. This does not relax the triangle or silhouette quality gates.
    canopy_scale=canopy_scale_override if canopy_scale_override is not None else (1.0,1.35,1.65)[level]
    expanded_leaf_patches=expand_foliage_islands(leaves,canopy_scale,span) if leaves else 0
    chosen=foliage
    bm.free()
    result=[o for o in (wood,leaves) if o is not None]
    if not result:raise RuntimeError("NO_RETAINED_GEOMETRY")
    return result,{"sourceComponents":len(parts),"sourceFoliageComponents":len(foliage),"keptFoliageComponents":len(chosen),"retainedFoliageTriangles":retained_leaf_triangles,"woodBudget":wood_target,"actualWoodTriangles":actual_wood,"leafBudget":actual_leaf_budget,"foliageRebalanced":actual_wood>wood_target,"structuralPruning":structural_pruning,"canopyScale":canopy_scale,"expandedLeafPatches":expanded_leaf_patches,"spatialTrim":locals().get("spatial_trim"),"generatedCards":0,"leafSurfaceSimplification":leaf_surface_reduction,"clusterReduction":cluster_details,"foliageMethod":"spatial_cluster_preserving" if cluster_details else "global_full_canopy_decimation_fail_closed","canopy3dCellRetention":round(canopy_cell_ratio,4),"canopy3dSourceCells":len(source_cells),"canopy3dRetainedCells":len(source_cells & reduced_cells)}

def glb_count(path):
    with path.open("rb") as f:
        magic,v,length=struct.unpack("<4sII",f.read(12))
        n,kind=struct.unpack("<I4s",f.read(8))
        if magic!=b"glTF" or v!=2 or length!=path.stat().st_size or kind!=b"JSON":raise RuntimeError("INVALID_GLB")
        j=json.loads(f.read(n))
    return sum(j["accessors"][p.get("indices",p["attributes"]["POSITION"])]["count"]//3 for node in j.get("nodes",[]) if "mesh" in node for p in j["meshes"][node["mesh"]]["primitives"] if p.get("mode",4)==4)

def export(objects,path):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in objects:obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(path),export_format="GLB",use_selection=True)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--part-limit",type=int)
    p.add_argument("--render-size",type=int,default=384,choices=(256,384,512,640),help="Diagnostic silhouette render resolution; never a quality approval")
    p.add_argument("--cycles-samples",type=int,default=4,choices=(4,8,12,24),help="Preview only; high-quality image approval is separate")
    a=p.parse_args(sys.argv[sys.argv.index("--")+1:])
    a.output.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    source=list(a.source.glob("*.gltf"))
    if len(source)!=1:raise RuntimeError("EXPECTED_ONE_GLTF")
    bpy.ops.import_scene.gltf(filepath=str(source[0]))
    originals=[o for o in bpy.context.scene.objects if o.type=="MESH"]
    for o in originals:o.hide_render=True
    scene=bpy.context.scene;scene.render.engine="CYCLES";scene.cycles.samples=a.cycles_samples;scene.cycles.use_denoising=False
    scene.render.resolution_x=a.render_size;scene.render.resolution_y=a.render_size;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.threads_mode="FIXED";scene.render.threads=2
    scene.render.film_transparent=True
    scene.world=bpy.data.worlds.new("Diagnostic world");scene.world.use_nodes=True
    scene.world.node_tree.nodes["Background"].inputs[0].default_value=(0.6,0.6,0.6,1)
    scene.world.node_tree.nodes["Background"].inputs[1].default_value=0.7
    bpy.ops.object.camera_add();cam=bpy.context.object;scene.camera=cam
    bpy.ops.object.light_add(type="AREA");light=bpy.context.object
    records=[]
    def save_checkpoint(complete=False):
        # Keep finished parts available even if a later render times out.
        report={"asset":source[0].stem,"parts":records,
                "completed":complete,"expectedParts":len(originals[:a.part_limit]),
                "approved":False,"placementAllowed":False,
                "visualReviewRequired":True,"devicePerformanceVerified":False}
        temporary=a.output/"rebuild-review.json.tmp"
        temporary.write_text(json.dumps(report,indent=2))
        temporary.replace(a.output/"rebuild-review.json")
    save_checkpoint()
    for index,src in enumerate(originals[:a.part_limit]):
        original,span=normalized(src);size=max(span)
        card_feasibility=foliage_card_feasibility(original)
        print("LOD_FOLIAGE_CARD_FEASIBILITY",json.dumps({"asset":source[0].stem,"part":index,**card_feasibility}),flush=True)
        if size<=0:raise RuntimeError("INVALID_BOUNDS")
        center=Vector((0,0,span.z/2))
        light.location=center+Vector((2,-3,4))*size
        light.data.energy=700*size**2;light.data.size=3*size
        light.rotation_euler=(center-light.location).to_track_quat("-Z","Y").to_euler()
        folder=a.output/f"part-{index:03d}";folder.mkdir(exist_ok=True)
        def render(prefix):
            for name,dir in (("front",(1,-1,0.45)),("rear",(-1,1,0.45))):
                cam.location=center+Vector(dir).normalized()*size*2.2
                cam.rotation_euler=(center-cam.location).to_track_quat("-Z","Y").to_euler()
                scene.render.filepath=str(folder/(prefix+"-"+name+".png"));bpy.ops.render.render(write_still=True)
        render("source");original.hide_render=True
        def silhouette_coverage(prefix,view):
            path=folder/(prefix+"-"+view+".png")
            img=bpy.data.images.load(str(path),check_existing=False)
            pixels=img.pixels[:]
            occupied=sum(1 for i in range(3,len(pixels),4) if pixels[i]>0.15)
            total=len(pixels)//4
            bpy.data.images.remove(img)
            return occupied/max(1,total)
        source_coverage={v:silhouette_coverage("source",v) for v in ("front","rear")}
        stats=[]
        records.append({"index":index,"sourceName":src.name,"sourceTriangles":tris(original),"dimensionsMeters":list(span),"foliageCardFeasibility":card_feasibility,"lods":stats})
        save_checkpoint()
        for level,budget in enumerate((12000,4000,1500)):
            scale_override=CANOPY_SCALE_RESEARCH.get(source[0].stem,{}).get(index,{}).get(level)
            objs,diag=spatial_lod(original,budget,span,level,scale_override)
            target=folder/f"lod{level}.glb"
            object_counts=[{"name":o.name,"triangles":tris(o)} for o in objs]
            export(objs,target)
            for o in objs:remove(o)
            actual=glb_count(target)
            print("LOD_EXPORT_AUDIT",json.dumps({"asset":source[0].stem,"part":index,"level":level,"budget":budget,"exportedTriangles":actual,"objectTriangles":object_counts,"diagnostics":diag}),flush=True)
            before=set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=str(target))
            imported=[o for o in bpy.data.objects if o not in before]
            render("lod"+str(level))
            coverage={v:silhouette_coverage("lod"+str(level),v) for v in ("front","rear")}
            coverage_ratio={v:round(coverage[v]/max(source_coverage[v],0.0001),4) for v in coverage}
            silhouette_passed=all(0.55<=coverage_ratio[v]<=1.45 for v in coverage_ratio)
            # Diagnostic feedback for per-part/per-LOD canopy compensation.
            # Report only: do not silently relax the silhouette or visual gate.
            lower=max(0.55/max(coverage_ratio[v],0.0001) for v in coverage_ratio)
            upper=min(1.45/max(coverage_ratio[v],0.0001) for v in coverage_ratio)
            suggested_area_factor=round(math.sqrt(max(0.01,lower)),3) if lower>1 else (round(math.sqrt(max(0.01,upper)),3) if upper<1 else 1.0)
            print("LOD_CANOPY_COMPENSATION_DIAGNOSTIC",json.dumps({"asset":source[0].stem,"part":index,"level":level,"currentScale":diag.get("canopyScale"),"coverageRatio":coverage_ratio,"suggestedAdditionalLinearScale":suggested_area_factor,"frontRearDisagree":lower>upper}),flush=True)
            # The next run can use measured per-part scale feedback; keep the
            # hard silhouette gate unchanged and never mark this candidate approved.
            if not silhouette_passed:
                feedback = {"asset": source[0].stem, "part": index, "level": level,
                            "previousScale": diag.get("canopyScale"),
                            "suggestedNextScale": round((diag.get("canopyScale") or 1.0) * suggested_area_factor, 4),
                            "frontRearDisagree": lower > upper,
                            "coverageRatio": coverage_ratio}
                feedback_path = folder / ("lod" + str(level) + "-scale-feedback.json")
                feedback_path.write_text(json.dumps(feedback, indent=2), encoding="utf-8")
            print("LOD_SILHOUETTE_AUDIT",json.dumps({"asset":source[0].stem,"part":index,"level":level,"coverageRatio":coverage_ratio,"passed":silhouette_passed}),flush=True)
            for o in imported:
                if o.type=="MESH":remove(o)
                else:bpy.data.objects.remove(o,do_unlink=True)
            stats.append({"level":level,"budget":budget,"triangles":actual,"budgetPassed":0<actual<=budget,"silhouetteCoverageRatio":coverage_ratio,"silhouettePassed":silhouette_passed,"bytes":target.stat().st_size,**diag})
            save_checkpoint()
        remove(original)
        save_checkpoint()
    # Storage bytes and GPU rendering complexity are separate measurements.
    source_bytes=sum(p.stat().st_size for p in a.source.rglob("*") if p.is_file())
    per_level={str(level):{
        "exportedGlbBytes":sum(part["lods"][level]["bytes"] for part in records),
        "exportedTriangles":sum(part["lods"][level]["triangles"] for part in records),
        "allTriangleBudgetsPassed":bool(records) and all(part["lods"][level]["budgetPassed"] for part in records),
        "allSilhouetteGatesPassed":bool(records) and all(part["lods"][level]["silhouettePassed"] for part in records),
    } for level in range(3)}
    report={"asset":source[0].stem,"parts":records,
            "storageAndRuntimeMetrics":{"sourceDirectoryBytes":source_bytes,
                "byLod":per_level,"fileSizeIsNotRuntimePerformance":True,
                "glbBytesExcludeRuntimeGpuTextureExpansion":True},
            "approved":False,"placementAllowed":False,
            "visualReviewRequired":True,"devicePerformanceVerified":False}
    report["completed"]=True
    report["expectedParts"]=len(originals[:a.part_limit])
    (a.output/"rebuild-review.json").write_text(json.dumps(report,indent=2))
if __name__=="__main__":main()
