"""Deterministic, fail-closed spatial foliage island selector (research only).

Keeps original island geometry, UVs and materials; returns indices only.
Selection does not imply silhouette, photoreal or publication approval.
"""
from collections import defaultdict
import heapq


def select_spatial_islands(islands, budget):
    """Select (cell, triangle_cost) islands by spatially balanced rounds.

    A per-cell minimum-cost candidate is offered each round. An island is
    accepted only if its complete triangle cost fits the remaining budget.
    The caller must validate exported triangles, canopy occupancy and images.
    """
    if not isinstance(budget, int) or budget < 1:
        raise ValueError("FOLIAGE_BUDGET_INVALID")
    cells = defaultdict(list)
    for index, island in enumerate(islands):
        cell, cost = island
        if not isinstance(cost, int) or cost < 1 or not isinstance(cell, tuple) or len(cell) != 3:
            raise ValueError("FOLIAGE_ISLAND_INVALID")
        cells[cell].append((cost, index))
    if not cells:
        raise ValueError("FOLIAGE_ISLANDS_EMPTY")
    for group in cells.values():
        heapq.heapify(group)
    ordered_cells = sorted(cells)
    kept = []
    spent = 0
    while True:
        advanced = False
        for cell in ordered_cells:
            group = cells[cell]
            while group and group[0][0] > budget - spent:
                heapq.heappop(group)
            if not group:
                continue
            cost, index = heapq.heappop(group)
            kept.append(index)
            spent += cost
            advanced = True
        if not advanced:
            break
    if not kept:
        raise ValueError("FOLIAGE_NO_FEASIBLE_ISLAND")
    return {"indices": sorted(kept), "triangles": spent,
            "cellsRepresented": len({islands[i][0] for i in kept}),
            "sourceCells": len(cells), "sourceIslands": len(islands),
            "retainedIslands": len(kept)}
