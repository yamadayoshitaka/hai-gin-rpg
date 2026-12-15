"""Publish regional assets only on the restored latest successful Pages snapshot."""
import json,hashlib,os,re,shutil,struct,sys
from pathlib import Path
root,world,build=map(Path,sys.argv[1:4]);revision=sys.argv[4]
sites=json.loads((build/"sites.json").read_text())
assert len(sites)==34 and len({s["id"] for s in sites})==34
atlas=json.loads((world/"design/silver-reign/eryndor-locations.json").read_text())
assert {s["id"] for s in sites}=={s["id"] for s in atlas["locations"] if s["id"]!="celestia-capital"}
stage=root/"stage-output";reg=stage/"regional";reg.mkdir(parents=True,exist_ok=True)
def write(p,v):
    p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
def check(p):
    with p.open("rb") as f:
        magic,version,size=struct.unpack("<4sII",f.read(12))
        n,kind=struct.unpack("<I4s",f.read(8));doc=json.loads(f.read(n))
    assert magic==b"glTF" and version==2 and size==p.stat().st_size and kind==b"JSON" and doc.get("meshes"),p
    return {"bytes":size,"meshes":len(doc["meshes"]),"materials":len(doc.get("materials",[])),"textures":len(doc.get("textures",[])),"sha256":hashlib.sha256(p.read_bytes()).hexdigest()}
rows=[]
for s in sites:
    source=build/"models"/(s["id"]+".glb");dest=reg/source.name
    quality=check(source);shutil.copy2(source,dest)
    s.update(status="placed",audit=quality,asset="../../stage-output/regional/"+source.name)
    rows.append({"id":s["id"],"name":s["name"],"category":"building" if s["type"] in ("capital","town") else "dungeon","kind":s["type"],"concept_group":"regional","url":"regional/"+source.name,"state_variants":{},"lod_variants":{},"source_catalog":"stage-output/regional-catalog.json","regional_site":True,"quality":quality})
write(stage/"regional-catalog.json",{"version":1,"models":rows})
# Register without removing any prior catalog entry.
for name in ("object-master.json","review-catalog.json"):
    p=stage/name;d=json.loads(p.read_text());key="models" if "models" in d else "assets"
    old=d.get(key,[]);ids={v["id"] for v in rows}
    d[key]=[e for e in old if e.get("id") not in ids]+rows
    for count in ("count","model_count","total_models"):
        if isinstance(d.get(count),int):d[count]=len(d[key])
    write(p,d)
# Overlay exactly the world runtime. Other viewers and existing binaries stay intact.
dst=root/"world-preview/src";dst.mkdir(parents=True,exist_ok=True)
modules=list((world/"src").glob("world-*.mjs"))+[world/"src/environment-clock.mjs",world/"src/weather-runtime.mjs"]
short=revision[:12]
pattern=r"(?P<path>\./(?:world-[\w-]+|environment-clock|weather-runtime)\.mjs)(?=['\x22])"
for p in modules:
    assert p.is_file(),p
    (dst/p.name).write_text(re.sub(pattern,lambda m:m.group("path")+"?v="+short,p.read_text()))
for p in modules:
    for rel in re.findall(r"from ['\x22]\./([^'\x22]+)['\x22]",p.read_text()):
        assert (dst/rel.split("?")[0]).is_file(),rel
html=(world/"silver-reign-field.html").read_text().replace("'./src/","'./world-preview/src/")
html=re.sub(r"(?P<path>\./world-preview/src/(?:world-[\w-]+|environment-clock|weather-runtime)\.mjs)(?=['\x22])",lambda m:m.group("path")+"?v="+short,html)
for rel in re.findall(r'["\x27]\./world-preview/action-src/([^"\x27?]+)',html):assert (root/"world-preview/action-src"/rel).is_file(),rel
(root/"silver-reign-field.html").write_text(html)
design=root/"world-preview/design/silver-reign";design.mkdir(parents=True,exist_ok=True)
shutil.copy2(world/"design/silver-reign/world-tile-layout.json",design/"world-tile-layout.json")
by_id={s["id"]:s for s in sites}
for p in atlas["locations"]:
    s=by_id.get(p["id"])
    if s:p.update(position=s["position"],originalPosition=s["originalPosition"],status="placed",assetId=s["id"])
atlas["notes"]=["Existing Celestia capital plus 34 generated regional sites. Candidate interiors and temporary floor transfer; physical Android verification pending."]
write(design/"eryndor-locations.json",atlas)
write(root/"world-preview/regional/manifest.json",{"version":1,"revision":revision,"sites":sites,"existingCapital":"celestia-capital","siteCount":35,"qualityStatus":"candidate_geometry_navigation_not_verified"})
(root/"world-preview/source-commit.txt").write_text(revision+"\n")
write(build/"publication-audit.json",{"revision":revision,"siteCount":35,"registeredModels":len(rows),"reused":sum(bool(s.get("reuse")) for s in sites),"generated":sum(not s.get("reuse") for s in sites),"models":rows,"note":"Physical device and navigation not yet verified."})
print("Verified 35 map destinations, 34 regional GLBs,",sum(s["audit"]["bytes"] for s in sites),"bytes.")
