"""Fast fail-closed validation of the stage catalog before Pages publication."""
import json
import struct
import sys
from pathlib import Path

def check(root, require_castle=True):
    root=Path(root).resolve()
    catalog=json.loads((root/"review-catalog.json").read_text())
    models=catalog["models"]
    if not isinstance(models,list) or not models:
        raise ValueError("Empty stage catalog")
    if require_castle and not any("castle-grand-hall-v1" in str(m.get("id",m.get("url",""))) for m in models):
        raise ValueError("Castle missing from catalog")
    checked=set()
    for model in models:
        for ref in [model["url"],*model.get("state_variants",{}).values(),*model.get("lod_variants",{}).values()]:
            p=(root/ref).resolve()
            if not p.is_relative_to(root) or not p.is_file():
                raise ValueError("Missing or invalid asset reference: "+str(ref))
            if p in checked:continue
            size=p.stat().st_size
            with p.open("rb") as fd:header=fd.read(12)
            if size<20 or len(header)!=12 or struct.unpack("<4sII",header)!=(b"glTF",2,size):
                raise ValueError("Invalid GLB: "+str(ref))
            checked.add(p)
    return len(checked)

if __name__=="__main__":
    try:
        count=check(sys.argv[1], require_castle='--allow-non-castle' not in sys.argv[2:])
        print(f"Stage catalog valid: {count} unique GLBs")
    except (OSError,ValueError,KeyError,TypeError,struct.error) as exc:
        print(f"Stage catalog incomplete: {exc}",file=sys.stderr)
        sys.exit(1)
