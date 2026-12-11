"""Verify both immutable transfer archives, build scoped per-character candidate index."""
import collections, hashlib, io, json, re, stat, zipfile
from pathlib import Path
from PIL import Image
base=Path("assets/face-jobs")
catalog=json.loads((base/"candidate-catalog-p538.json").read_text())
out=Path("work/p538");out.mkdir(parents=True,exist_ok=True)
seen=set();originals=set();counts=collections.Counter();by=collections.defaultdict(collections.Counter);index=collections.defaultdict(list)
for a in catalog["archives"]:
    p=Path(a["path"]);raw=p.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==a["sha256"]
    assert hashlib.sha1(("blob "+str(len(raw))+"\0").encode()+raw).hexdigest()==a["git_blob"]
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        infos=z.infolist()
        assert len(infos)==a["count"]+3 and len({i.filename for i in infos})==len(infos)
        assert sum(i.file_size for i in infos)<100_000_000 and not any(stat.S_ISLNK(i.external_attr>>16) for i in infos)
        assert z.testzip() is None
        m=json.loads(z.read("manifest.json"))
        assert m["schema"]=="hai-gin-candidate-handoff-transfer-v1" and m["approved"] is False
        assert len(m["files"])==a["count"]
        names=set()
        for r in m["files"]:
            n=r["filename"];c=r["character"];s=r["status"]
            assert re.fullmatch(r"(review|supplement|rejected)/[a-z0-9_-]+/[a-z0-9_-]+\.webp",n)
            assert n.split("/")[:2]==[s,c] and n not in names
            assert r["approved"] is False and r["transfer_only"] is True
            b=z.read(n);h=hashlib.sha256(b).hexdigest();o=r["original_png_sha256"]
            assert h==r["sha256"] and len(b)==r["bytes"] and re.fullmatch(r"[0-9a-f]{64}",o)
            assert h not in seen and o not in originals,"duplicate across archives"
            with Image.open(io.BytesIO(b)) as im:
                assert im.format=="WEBP" and list(im.size)==r["native_size"];im.load()
            names.add(n);seen.add(h);originals.add(o);counts[s]+=1;by[c][s]+=1
            if c!="asshi":
                index[c].append({"archive":a["path"],"archive_sha256":a["sha256"],"member":n,"sha256":h,"stage":r["stage"],"size":r["native_size"],"status":s,"approved":False})
        assert names|{"README.md","manifest.json","original_png_manifest.json"}==set(z.namelist())
        if a["count"]==26:assert m["additional_only"] is True and all(r["status"]=="review" for r in m["files"])
assert counts=={"review":64,"supplement":6,"rejected":9} and len(seen)==79
for c,v in catalog["characters"].items():
    assert sum(by[c].values())==v["total"] and by[c]["review"]==v["review"],c
assert set(by)==set(catalog["characters"])
for c,rows in index.items():
    (out/(c+".json")).write_text(json.dumps({"character":c,"records":rows,"formal_approved":0},indent=2))
audit={"received":79,"validated":79,"additional_validated":26,"duplicates":0,"status_counts":dict(counts),"character_counts":{c:dict(v) for c,v in by.items()},"formal_approved":0,"geometry_started":False,"asshi":"archive verified; no extracted image or per-image index published"}
(out/"audit.json").write_text(json.dumps(audit,indent=2))
print("P538_CANDIDATE_CATALOG_VERIFIED",json.dumps(audit),flush=True)
