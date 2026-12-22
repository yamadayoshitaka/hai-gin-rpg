"""Export a separate candidate OBJ without changing topology or original source."""
from pathlib import Path
import math

def export(source_obj,output_obj,base_coordinates,deformed,approval,max_shift):
    if approval.get("approved") is not True or approval.get("identityReviewed") is not True:
        raise ValueError("explicit candidate approval required")
    src,dst=Path(source_obj),Path(output_obj)
    if src.resolve()==dst.resolve() or dst.exists(): raise ValueError("separate new output required")
    if not math.isfinite(max_shift) or max_shift<=0: raise ValueError("invalid limit")
    corrections=deformed["coordinates"]
    lines=src.read_text().splitlines(keepends=True)
    index=0
    seen=set()
    for i,line in enumerate(lines):
        if not line.startswith("v "): continue
        key=str(index)
        index+=1
        if key not in corrections: continue
        old=base_coordinates[key]
        new=corrections[key]
        delta=[b-a for a,b in zip(old,new)]
        if len(delta)!=3 or not all(math.isfinite(x) for x in delta) or math.dist(old,new)>max_shift+1e-9:
            raise ValueError("invalid displacement")
        fields=line.split()
        xyz=[float(x)+d for x,d in zip(fields[1:4],delta)]
        lines[i]="v "+" ".join(format(x,".9g") for x in xyz)+(" "+" ".join(fields[4:]) if len(fields)>4 else "")+"\n"
        seen.add(key)
    if seen!=set(corrections): raise ValueError("missing source vertex")
    dst.write_text("".join(lines))
    return {"vertexCount":index,"correctedCount":len(seen),"topologyChanged":False}
