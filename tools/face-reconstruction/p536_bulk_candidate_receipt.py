"""Validate and stage the 53-image handoff without approving originals."""
import collections, hashlib, io, json, re, stat, zipfile
from pathlib import Path
from PIL import Image
src=Path("assets/face-jobs/hai-gin-originals-53-transfer.zip")
out=Path("work/p536")
out.mkdir(parents=True,exist_ok=True)
with zipfile.ZipFile(src) as z:
    infos=z.infolist()
    assert len(infos)==56 and len({i.filename for i in infos})==56
    assert sum(i.file_size for i in infos)<100_000_000
    assert all(not stat.S_ISLNK(i.external_attr>>16) for i in infos)
    m=json.loads(z.read("manifest.json"))
    assert m["schema"]=="hai-gin-candidate-handoff-transfer-v1" and m["approved"] is False
    rows=m["files"]
    assert len(rows)==53
    names=set();counts=collections.Counter();characters=collections.Counter()
    for r in rows:
        n=r["filename"]
        assert re.fullmatch(r"(review|supplement|rejected)/[a-z0-9_-]+/[a-z0-9_-]+\.webp",n)
        assert n not in names and n.split("/")[:2]==[r["status"],r["character"]]
        assert r["approved"] is False and r["transfer_only"] is True
        names.add(n)
        raw=z.read(n)
        assert len(raw)==r["bytes"] and hashlib.sha256(raw).hexdigest()==r["sha256"],n
        with Image.open(io.BytesIO(raw)) as im:
            assert im.format=="WEBP" and list(im.size)==r["native_size"],n
            im.load()
        dest=out/"candidates"/n
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(raw)
        counts[r["status"]]+=1;characters[r["character"]]+=1
    assert names|{"README.md","manifest.json","original_png_manifest.json"}==set(z.namelist())
    assert dict(counts)==m["by_status"] and dict(characters)==m["by_character"]
    assert counts=={"review":38,"supplement":6,"rejected":9}
    for name in ("README.md","manifest.json","original_png_manifest.json"):
        (out/name).write_bytes(z.read(name))
audit={"received":53,"validated":53,"by_status":dict(counts),"by_character":dict(characters),"source_zip_sha256":hashlib.sha256(src.read_bytes()).hexdigest(),"transfer_only":True,"formal_approved":0,"geometry_started":False,"next_action":"Review each candidate against identity source; map and validate cells before native PNG intake. Never use rejected candidates for reconstruction."}
(out/"intake-audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
print("P536_CANDIDATE_INTAKE_VERIFIED",json.dumps(audit,ensure_ascii=False))
