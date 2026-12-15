"""Stage source inventory and strict input gate. No placeholder assets."""
import argparse,json,re,struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
VIEWS="front rear left right top bottom front_left front_right rear_left rear_right".split()
def inventory():
    src=(ROOT/"src/object-master-definitions.js").read_text()
    block=src.split("export const OBJECT_CATALOG=Object.freeze({",1)[1].split("\n});",1)[0]
    rows=[]
    for line in block.splitlines():
        m=re.match(r"\s*(\w+):\{id:'([^']+)',name:'([^']+)',category:'([^']+)',kind:'([^']+)'",line)
        if not m: continue
        _,id,name,category,kind=m.groups()
        dims=[re.search(k+r":(\w+)",line).group(1) for k in ("widthCells","depthCells")]
        rows.append(dict(id=id,name=name,category=category,kind=kind,footprint=[int(x) if x.isdigit() else x for x in dims],interior="enterable:true" in line))
    tiles=(ROOT/"src/tile-library.js").read_text().split("const defs=[",1)[1].split("];",1)[0]
    for id,name,cat in re.findall(r"\['([^']+)','([^']+)','([^']+)'",tiles):
        rows.append(dict(id="tile_"+id,name=name,category=cat,kind="tile",footprint=[1,1],interior=False))
    for id,name,kind in [("rock_prop","岩","prop"),("grass_clump","草むら","vegetation"),("road_curve","曲線道路","road"),("road_junction","交差点","road"),("road_slope","坂道","road"),("road_crater","道路の穴","road"),("suspension_bridge","吊り橋","bridge"),("world_map","ワールドマップ","map"),("town_map","街マップ","map"),("dungeon_map","地下マップ","map")]:
        if not any(r["id"]==id for r in rows):
            rows.append(dict(id=id,name=name,category="追加調査対象",kind=kind,footprint=None,interior=False))
    assert len({r["id"] for r in rows})==len(rows)
    for r in rows:
        k=r["kind"]; id=r["id"]
        r["required"]=VIEWS+["basecolor","height","damaged","broken"]
        if r["interior"]: r["required"]+=["interior","floorplan","section"]
        r["animation"]=["impact","damage","collapse"]
        if k=="vegetation" or id in ("tile_grass","tile_flower"): r["animation"]+=["wind","burn"]
        if k=="bridge": r["animation"]+=["deck_break","span_collapse"]
        if k in ("tile","road"): r["animation"]+=["crater"]
        if r["interior"] or "door" in id or "chest" in id: r["animation"]+=["open","close"]
        if any(x in id for x in ("water","river","fountain","lava")): r["animation"]+=["flow"]
        if any(x in id for x in ("torch","brazier","fireplace")): r["animation"]+=["flame"]
    return rows
def png_size(p):
    with p.open("rb") as f: h=f.read(24)
    if len(h)!=24 or h[:8]!=b"\x89PNG\r\n\x1a\n" or h[12:16]!=b"IHDR": raise ValueError("invalid PNG")
    return struct.unpack(">II",h[16:24])
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",type=Path,default=ROOT/"assets/stage-source");p.add_argument("--output",type=Path,default=ROOT/"stage-output");p.add_argument("--target",default="all");p.add_argument("--inventory-only",action="store_true");a=p.parse_args()
    rows=inventory();a.output.mkdir(parents=True,exist_ok=True)
    (a.output/"inventory.json").write_text(json.dumps(rows,ensure_ascii=False,indent=2))
    selected=[r for r in rows if a.target in ("all",r["id"])]
    if not selected: raise SystemExit("unknown target")
    audit=[]
    for r in selected:
        issues=[]
        for slot in r["required"]:
            f=a.input/r["id"]/(slot+".png")
            try:
                if min(png_size(f))<512: issues.append(slot+": native resolution below 512")
            except (OSError,ValueError): issues.append(slot+": missing or invalid")
        audit.append(dict(id=r["id"],issues=issues,status="blocked" if issues else "input_ready"))
    (a.output/"audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    print("Inventory:",len(rows),"Selected:",len(selected),"Blocked:",sum(bool(r["issues"]) for r in audit))
    if not a.inventory_only and any(r["issues"] for r in audit): raise SystemExit(2)
if __name__=="__main__": main()
