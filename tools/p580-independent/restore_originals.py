"""Restore source images only from a pinned Git archive checkout."""
import argparse,base64,io,zipfile,json
from pathlib import Path
from PIL import Image

def restore(source,out):
    parts=sorted(source.glob("part-*.b64"))
    if len(parts)!=11:
        raise ValueError("Expected eleven pinned archive chunks")
    raw=base64.b64decode(b"".join(p.read_bytes().strip() for p in parts),validate=True)
    out.mkdir(parents=True,exist_ok=True)
    inventory=[]
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        for entry in archive.infolist():
            if entry.is_dir() or Path(entry.filename).suffix.lower() not in {".png",".jpg",".jpeg",".webp"}:
                continue
            target=(out/entry.filename).resolve()
            if not target.is_relative_to(out.resolve()):
                raise ValueError("Unsafe archive path")
            data=archive.read(entry)
            with Image.open(io.BytesIO(data)) as image:
                image.verify()
            with Image.open(io.BytesIO(data)) as image:
                width,height=image.size
            target.parent.mkdir(parents=True,exist_ok=True)
            target.write_bytes(data)
            inventory.append({"file":entry.filename,"width":width,"height":height})
    if not inventory:
        raise ValueError("No source images restored")
    (out/"inventory.json").write_text(json.dumps(inventory,indent=2),encoding="utf-8")

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("source",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    restore(a.source,a.out)
