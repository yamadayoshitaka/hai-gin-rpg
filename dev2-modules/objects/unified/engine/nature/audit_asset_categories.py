"""Non-destructive parallel regression audit of all nature recipe categories.

Checks recipe integrity and records outstanding evidence. Never auto-approves or
rebuilds a five-cycle rejected candidate; no registry/map writes.
"""
import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GROUPS = {
    "vegetation": {"grassland", "flowermeadow", "grass", "shrub"},
    "trees": {"tree", "forest"},
    "rock_mountain": {"rock", "snowmountain", "cliff"},
    "roads": {"road", "cobblestone"},
    "water": {"river", "waterfall", "shallows"},
    "other_terrain": {"sand", "snow", "ice", "mud", "forestfloor", "wasteland", "lava"},
}

def audit(group, recipes):
    items = recipes["items"]
    keys = [x.get("key") for x in items]
    duplicate = sorted({k for k in keys if keys.count(k) > 1})
    malformed = [i for i, x in enumerate(items) if not all(x.get(k) for k in ("key", "name", "shape", "source"))]
    selected = [x for x in items if x.get("key") in GROUPS[group]]
    report = {
        "group": group, "recipes": [x["key"] for x in selected],
        "checks": {"uniqueKeys": not duplicate, "requiredFields": not malformed},
        "errors": {"duplicateKeys": duplicate, "malformedRows": malformed},
        "qualityStatus": "NOT_VERIFIED",
        "missingRecipe": not bool(selected),
        "pendingEvidence": ["individual GLB + SHA", "real PBR maps and source/license",
                            "near/mid/far geometry and mobile cost", "seams and terrain fit",
                            "individual viewer render", "2D save to 3D load regression"],
        "registryMutation": False, "mapMutation": False,
    }
    return report

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--group", choices=sorted(GROUPS), required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    recipes = json.loads((ROOT / "recipes.json").read_text(encoding="utf-8"))
    report = audit(args.group, recipes)
    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))
    if not all(report["checks"].values()):
        raise SystemExit("RECIPE_REGRESSION_FAILED")

if __name__ == "__main__":
    main()
