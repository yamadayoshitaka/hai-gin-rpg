"""Compare explicitly aligned reference and rendered views; never infer alignment."""
import argparse,json
from pathlib import Path
from PIL import Image,ImageChops
import numpy as np
p=argparse.ArgumentParser()
p.add_argument("root",type=Path)
a=p.parse_args()
rows=[]
for folder in sorted(a.root.iterdir()):
    if not folder.is_dir():continue
    manifest=folder/"comparison-views.json"
    if not manifest.exists():continue
    for view in json.loads(manifest.read_text()):
        ref=folder/view["reference"];render=folder/view["render"]
        if not ref.is_file() or not render.is_file() or not view.get("camera_aligned"):
            rows.append({"asset":folder.name,"view":view["name"],"status":"blocked"});continue
        with Image.open(ref) as im:r=im.convert("RGB")
        with Image.open(render) as im:s=im.convert("RGB")
        if r.size!=s.size:
            rows.append({"asset":folder.name,"view":view["name"],"status":"resolution_mismatch"});continue
        diff=ImageChops.difference(r,s)
        score=1-float(np.asarray(diff,dtype=np.float32).mean())/255
        diff.save(folder/(view["name"]+"-difference.jpg"),quality=95)
        rows.append({"asset":folder.name,"view":view["name"],"pixel_similarity":score,"status":"candidate" if score>=.95 else "needs_review"})
(a.root/"visual-comparison.json").write_text(json.dumps({"views":rows,"status":"review_only" if rows else "blocked_no_aligned_views"},indent=2))
