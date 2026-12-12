import json,re,argparse
from pathlib import Path
DIRECTIONS={"front":"front","back":"back","left":"left","right":"right","left_profile":"left","right_profile":"right","left_45":"front_left","right_45":"front_right","left_rear_45":"back_left","right_rear_45":"back_right","top":"top","bottom":"bottom"}
def register(root):
    inventory=json.loads((root/"inventory.json").read_text())
    cells=[]
    for item in inventory:
        p=Path(item["file"])
        group=p.parent.name
        if group not in ("bald","hair","assy"):
            continue
        name=re.sub(r"_[0-9a-f]{12}$","",p.stem)
        direction=DIRECTIONS.get(name)
        cells.append({"id":group+"_"+name,"group":group,"file":item["file"],"native_width":item["width"],"native_height":item["height"],"direction":direction,"geometry_reference":direction is not None})
    missing={g:sorted(set(DIRECTIONS.values())-{c["direction"] for c in cells if c["group"]==g}) for g in ("bald","hair","assy")}
    report={"cells":cells,"missing_directions":missing,"counts":{g:sum(c["group"]==g for c in cells) for g in missing},"calibration_complete":False,"releaseApproved":False}
    (root/"registration_review.json").write_text(json.dumps(report,indent=2))
    print(json.dumps(report,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);register(p.parse_args().root)
