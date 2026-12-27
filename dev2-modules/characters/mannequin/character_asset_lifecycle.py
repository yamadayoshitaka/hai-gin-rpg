"""Per-character generated-asset deletion planning. No destructive execution."""
import json,pathlib
ROOT=pathlib.PurePosixPath("dev2-modules/characters/generated")
def plan(manifest,other_manifests=()):
    cid=manifest["character_id"]
    if not cid or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_-" for c in cid):
        raise ValueError("unsafe character ID")
    owned=set()
    for raw in manifest.get("owned_files",[]):
        p=pathlib.PurePosixPath(raw)
        if p.is_absolute() or ".." in p.parts or not p.parts:raise ValueError("unsafe owned path")
        owned.add(str(ROOT/cid/p))
    referenced={p for m in other_manifests for p in m.get("shared_references",[])}
    return {"character_id":cid,"dry_run":True,"delete_candidates":sorted(owned-referenced),
            "blocked_shared":sorted(owned&referenced),"shared_assets_preserved":manifest.get("shared_references",[]),
            "confirmation_required":True,"remove_registry_entry_after_success":True}
if __name__=="__main__":
    import sys
    with open(sys.argv[1]) as f:m=json.load(f)
    print(json.dumps(plan(m),indent=2))
