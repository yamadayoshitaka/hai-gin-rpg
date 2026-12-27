"""Fail-closed deletion planner for per-character generated assets. Never deletes files."""
import json
import pathlib
import re

ROOT = pathlib.PurePosixPath("dev2-modules/characters/generated")
ID_RE = re.compile(r"^[A-Za-z0-9_-]+$")

def _owned_path(character_id, raw):
    if not isinstance(raw, str) or not raw or "\\\\" in raw or "\\x00" in raw:
        raise ValueError("unsafe owned path")
    p = pathlib.PurePosixPath(raw)
    if p.is_absolute() or any(part in (".", "..") for part in raw.split("/")) or not p.parts:
        raise ValueError("unsafe owned path")
    return str(ROOT / character_id / p)

def plan(manifest, other_manifests=()):
    cid = manifest["character_id"]
    if not isinstance(cid, str) or not ID_RE.fullmatch(cid):
        raise ValueError("unsafe character ID")
    owned = {_owned_path(cid, p) for p in manifest.get("owned_files", [])}
    references = set()
    for other in other_manifests:
        if other.get("character_id") == cid:
            continue
        references.update(other.get("shared_references", []))
        references.update(other.get("external_references", []))
    return {
        "character_id": cid,
        "dry_run": True,
        "delete_candidates": sorted(owned - references),
        "blocked_shared": sorted(owned & references),
        "shared_assets_preserved": manifest.get("shared_references", []),
        "confirmation_required": True,
        "remove_registry_entry_after_success": True,
    }

if __name__ == "__main__":
    import sys
    with open(sys.argv[1], encoding="utf-8") as f:
        m = json.load(f)
    print(json.dumps(plan(m), indent=2))
