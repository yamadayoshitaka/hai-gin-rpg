# Execute only after all independently validated quality gates pass.
set -euo pipefail
git fetch origin face-viewer-registry
git worktree add --detach /tmp/p330-registry origin/face-viewer-registry
python3 - <<'PY'
import json,hashlib,shutil,re
from pathlib import Path
o=Path("work/p321");a=json.loads((o/"audit.json").read_text());assert a["quality_pass"] and a["artifact_gate"]
q=o/"Lucia_P330_REVIEW.glb";root=Path("/tmp/p330-registry");p=root/"face-registry/manifest.json";m=json.loads(p.read_text());assert m["schema"]==1
prev=m["characters"].get("lucia");assert not prev or int(prev["version"][1:])<330
assert 20<=q.stat().st_size<100000000
path="face-registry/models/lucia/review.glb";dest=root/path;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(q,dest)
m["characters"]["lucia"]={"version":"P330","filename":"Lucia_P330_REVIEW.glb","path":path,"bytes":q.stat().st_size,"sha256":hashlib.sha256(q.read_bytes()).hexdigest(),"meshes":a["glb_manifest"]["meshes"],"animations":a["glb_manifest"]["animations"],"releaseApproved":False}
p.write_text(json.dumps(m,indent=2)+"\n")
PY
git -C /tmp/p330-registry config user.name "github-actions[bot]"
git -C /tmp/p330-registry config user.email "41898282+github-actions[bot]@users.noreply.github.com"
git -C /tmp/p330-registry add face-registry/manifest.json face-registry/models/lucia/review.glb
git -C /tmp/p330-registry commit -m "P330 verified Lucia review only"
git -C /tmp/p330-registry push origin HEAD:face-viewer-registry
curl --fail --retry 5 --retry-all-errors -L "https://raw.githubusercontent.com/yamadayoshitaka/hai-gin-rpg/face-viewer-registry/face-registry/models/lucia/review.glb?run=$GITHUB_RUN_ID" -o /tmp/p330-public.glb
cmp /tmp/p330-public.glb work/p321/Lucia_P330_REVIEW.glb
curl --fail --retry 5 --retry-all-errors -L "https://raw.githubusercontent.com/yamadayoshitaka/hai-gin-rpg/face-viewer-registry/face-registry/manifest.json?run=$GITHUB_RUN_ID" -o /tmp/p330-public.json
python3 - <<'PY'
import json
from pathlib import Path
p=Path("work/p321/audit.json");a=json.loads(p.read_text());m=json.loads(Path("/tmp/p330-public.json").read_text())["characters"]["lucia"];assert m["sha256"]==a["full_glb"]["sha256"] and m["version"]=="P330"
a["registry_verified"]=True;p.write_text(json.dumps(a,indent=2))
PY
