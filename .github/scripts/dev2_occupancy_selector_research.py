"""Research-only occupancy-aware foliage selector; no Blender dependency.

Greedy marginal 3D voxel coverage per triangle, with deterministic tie-breaking.
Selection is fail-closed and does not imply visual/LOD approval.
"""
def select_coverage_islands(islands, budget, min_coverage=0.55):
    """islands: iterable of (triangle_cost, iterable_of_occupied_voxel_keys)."""
    if not isinstance(budget,int) or budget<1:
        raise ValueError("FOLIAGE_BUDGET_INVALID")
    if not 0 < min_coverage <= 1:
        raise ValueError("FOLIAGE_COVERAGE_THRESHOLD_INVALID")
    records=[]
    source=set()
    for index,(cost,voxels) in enumerate(islands):
        voxels=frozenset(tuple(v) for v in voxels)
        if not isinstance(cost,int) or cost<1 or not voxels:
            raise ValueError("FOLIAGE_ISLAND_INVALID")
        records.append((index,cost,voxels))
        source.update(voxels)
    if not records:
        raise ValueError("FOLIAGE_ISLANDS_EMPTY")
    retained=set()
    chosen=[]
    chosen_set=set()
    remaining=budget
    while True:
        candidates=[]
        for index,cost,voxels in records:
            if index in chosen_set or cost>remaining:
                continue
            gain=len(voxels-retained)
            # Prefer highest marginal voxel coverage per triangle.
            # Use integer cross multiplication for stable ordering.
            candidates.append((index,cost,voxels,gain))
        if not candidates:
            break
        best=candidates[0]
        for candidate in candidates[1:]:
            _,cost,_,gain=candidate
            _,bcost,_,bgain=best
            if gain*bcost>bgain*cost or (
                gain*bcost==bgain*cost and (gain>bgain or (
                    gain==bgain and candidate[0]<best[0]))):
                best=candidate
        index,cost,voxels,gain=best
        if gain==0:
            break
        chosen.append(index)
        chosen_set.add(index)
        retained.update(voxels)
        remaining-=cost
    ratio=len(retained)/len(source)
    if ratio<min_coverage:
        raise RuntimeError(
            f"CANOPY_COVERAGE_BUDGET_INFEASIBLE: {ratio:.4f} < {min_coverage:.4f}"
        )
    return {"indices":sorted(chosen),"triangles":budget-remaining,
            "sourceCells":len(source),"retainedCells":len(retained),
            "coverageRatio":ratio}
