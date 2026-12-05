"""Validate new sheet against the fixed composition contract; never regenerate inside CI."""
from pathlib import Path
import hashlib,json
from PIL import Image
root=Path("tools/face-reconstruction/templates/one-sheet")
m=json.loads((root/"manifest.json").read_text())
p=Path(m["template"]);src=Path(m["input"])
def gitsha(q):
    b=q.read_bytes();return hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()
assert gitsha(p)==m["template_git_blob"],"registered source template changed"
for q in (p,src):
    with Image.open(q) as im:assert list(im.size)==m["canvas"],"expected fixed 1536x1024 composition"
print("P326 intake",src,"sha256",hashlib.sha256(src.read_bytes()).hexdigest())
