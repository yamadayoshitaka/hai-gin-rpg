"""Combine independently generated audio artifacts; preserve approval boundaries."""
import json
import pathlib
import shutil
import tempfile

def main():
    base=pathlib.Path("generated/audio")
    bgm=pathlib.Path("generated/bgm-audio")
    out=pathlib.Path("generated/audio-unified")
    if out.exists(): raise ValueError("Output already exists")
    combined={}
    approved={}
    sources=[]
    for root,index in [(base,"audio-build-inventory.json"),(bgm,"bgm-registry.json")]:
        entries=json.loads((root/index).read_text())
        for ident,entry in entries.items():
            if ident in combined: raise ValueError("Duplicate ID: "+ident)
            name=pathlib.Path(entry["url"]).name
            if name!=ident+".ogg": raise ValueError("Invalid asset filename: "+name)
            source=root/name
            if not source.is_file() or source.stat().st_size==0: raise ValueError("Missing asset: "+ident)
            record={**entry,"url":"generated/audio-unified/"+name}
            combined[ident]=record
            if record.get("licenseVerified") is True and record.get("commercialUse") is True and record.get("redistributionAllowed") is True:
                approved[ident]=record
            sources.append((source,name))
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        stage=pathlib.Path(tmp)/"unified"
        stage.mkdir()
        for source,name in sources: shutil.copyfile(source,stage/name)
        for name,data in [("audio-build-inventory.json",combined),("audio-assets.json",approved),("audio-build-report.json",{"total":len(combined),"approved":len(approved),"pending":sorted(set(combined)-set(approved)),"oggBytes":sum(p.stat().st_size for p in stage.glob("*.ogg"))})]:
            (stage/name).write_text(json.dumps(data,ensure_ascii=False,indent=2))
        stage.rename(out)
    print("Unified",len(combined),"assets;",len(approved),"approved")

if __name__=="__main__":
    main()
