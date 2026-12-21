import json
import subprocess
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

def plan():
    manifest = json.loads(Path("dev2/manifest.json").read_text())
    modules = {m["id"]: m for m in manifest["modules"]}
    def revision(mid):
        branch = "dev2-" + mid
        result = subprocess.check_output(["git", "ls-remote", "--exit-code", "origin", "refs/heads/" + branch], text=True)
        return mid, result.split()[0]
    with ThreadPoolExecutor(max_workers=4) as pool:
        revisions = dict(pool.map(revision, modules))
    changed = {mid for mid, m in modules.items() if revisions[mid] != m.get("sourceRevision")}
    pending = set(modules)
    completed = set()
    layers = []
    while pending:
        ready = sorted(mid for mid in pending if set(modules[mid].get("dependencies", [])) <= completed)
        if not ready:
            raise ValueError("Unknown dependency or dependency cycle")
        layers.append(ready)
        completed.update(ready)
        pending.difference_update(ready)
    affected = set(changed)
    for layer in layers:
        for mid in layer:
            if set(modules[mid].get("dependencies", [])) & affected:
                affected.add(mid)
    return {"revisions": revisions, "changed": sorted(changed), "layers": [[mid for mid in layer if mid in affected] for layer in layers if any(mid in affected for mid in layer)]}

if __name__ == "__main__":
    print(json.dumps(plan(), ensure_ascii=False, indent=2))
