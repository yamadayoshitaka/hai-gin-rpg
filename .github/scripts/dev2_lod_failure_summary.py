#!/usr/bin/env python3
"""Read-only comparison of unapproved vegetation LOD review JSON files.

Usage: python3 .github/scripts/dev2_lod_failure_summary.py output/rebuild-review.json [...]
Never grants photoreal approval or publication permission.
"""
import argparse
import json
from pathlib import Path

def summarize(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    rows = []
    errors = []
    if not isinstance(data.get("parts"), list):
        errors.append("MISSING_PARTS")
    for part in data.get("parts", []):
        levels = [lod.get("level") for lod in part.get("lods", [])]
        if len(levels) != 3 or sorted(levels) != [0, 1, 2]:
            errors.append(f"PART_{part.get('index')}_INCOMPLETE_LODS")
        for lod in part.get("lods", []):
            ratios = lod.get("coverageRatio") or lod.get("silhouetteCoverageRatio") or {}
            if not isinstance(ratios, dict):
                ratios = {}
            rows.append({
                "part": part.get("index"),
                "lod": lod.get("level"),
                "triangles": lod.get("triangles"),
                "budget": lod.get("budget"),
                "budgetPassed": (lod.get("budgetPassed") is True
                                 and isinstance(lod.get("triangles"), int)
                                 and 0 < lod["triangles"] <= {0:12000,1:4000,2:1500}.get(lod.get("level"), 0)
                                 and lod.get("budget") == {0:12000,1:4000,2:1500}.get(lod.get("level"))),
                "silhouettePassed": (lod.get("silhouettePassed") is True
                                     and all(isinstance(ratios.get(v), (int, float))
                                             and not isinstance(ratios.get(v), bool)
                                             and 0.55 <= ratios[v] <= 1.45
                                             for v in ("front", "rear"))),
                "front": ratios.get("front"),
                "rear": ratios.get("rear"),
            })
    return {
        "asset": data.get("asset"),
        "source": str(path),
        "completed": data.get("completed") is True,
        "expectedParts": data.get("expectedParts"),
        "partsFound": len(data.get("parts", [])),
        "lods": rows,
        "errors": errors,
        "photorealApproved": False,
        "placementAllowed": False,
        "publicationAllowed": False,
        "requiresHumanVisualReview": True,
    }

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("reviews", nargs="+", type=Path)
    args = parser.parse_args()
    summaries = [summarize(p) for p in args.reviews]
    print(json.dumps(summaries, ensure_ascii=False, indent=2))
    return 1 if any(
        s["errors"] or not s["completed"] or not isinstance(s["expectedParts"], int)
        or s["expectedParts"] < 1 or s["expectedParts"] != s["partsFound"]
        or not s["lods"] or any(not x["budgetPassed"] or not x["silhouettePassed"] for x in s["lods"])
        for s in summaries
    ) else 0

if __name__ == "__main__":
    raise SystemExit(main())
