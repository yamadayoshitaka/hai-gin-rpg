"""Restore the exact successful Lucia original cells, not a prior mesh."""
import base64,io,zipfile,json,hashlib
from pathlib import Path
from p545_current_reference_quality import DETAIL
def restore_lucia(c,src):
    assert c=="lucia"
    root=Path("assets/face-jobs/lucia/three-sheet-v1/p503-native")
    raw=base64.b64decode("".join(p.read_text().strip() for p in sorted(root.glob("part-*.b64"))),validate=True)
    assert hashlib.sha256(raw).hexdigest()=="d2ee7a6490faf1707ec16db1da5db106a4bb301e8dcc58face60e4ed6e6d1b05"
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        m=json.loads(z.read("candidate_manifest.json"))
        assert m["character"]==c and len(m["slots"])==60
        for k,r in m["slots"].items():
            b=z.read(r["path"]);assert hashlib.sha256(b).hexdigest()==r["sha256"]
            dest=src/(k+".png");dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
            r.update(path=k+".png",member_sha256=r["sha256"],kind="detail" if k.split("/")[-1] in DETAIL else "silhouette")
    (src/"candidate_manifest.json").write_text(json.dumps(m))
    return m,{}
