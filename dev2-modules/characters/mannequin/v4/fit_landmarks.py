#!/usr/bin/env python3
"""Deterministic bounded fit from human-verified measurements to V4 morph preset.
No automatic image understanding or identity-match claim.
"""
import argparse, json, math
from pathlib import Path

# Each observation is a dimensionless ratio relative to reference face width.
# A zero-centered ratio offset of +/- span maps to morph -1..1.
MAPPING={
 "nose_width_ratio":("nose","nose-width",0.22,0.09),
 "nose_length_ratio":("nose","nose-length",0.35,0.13),
 "mouth_width_ratio":("mouth","mouth-width",0.40,0.14),
 "upper_lip_ratio":("mouth","upperlip-height",0.08,0.05),
 "lower_lip_ratio":("mouth","lowerlip-height",0.11,0.06),
 "eye_spacing_ratio":("eyes","eyes-distance",0.46,0.12),
 "eye_height_ratio":("eyes","eyes-height",0.16,0.07),
 "chin_length_ratio":("chin","chin-height",0.18,0.08),
 "ear_height_ratio":("ears","ears-height",0.34,0.12)
}
def fit(measurements, schema):
    shape={};report={"observations":{},"unmapped":[],"warnings":[]}
    for key,value in measurements.items():
        if key not in MAPPING:report["unmapped"].append(key);continue
        if not isinstance(value,(int,float)) or not math.isfinite(value) or value<=0 or value>=2:raise ValueError("Invalid ratio "+key)
        group,token,neutral,span=MAPPING[key]
        # Prefer exact anatomical control families. The previous substring lookup
        # rejected many legitimate MakeHuman controls as ambiguous.
        candidates=[(name,c) for name,c in schema.items()
                    if c.get("group")==group and token in name.lower()]
        if not candidates:
            candidates=[(name,c) for name,c in schema.items()
                        if c.get("group")==group and token.split("-")[-1] in name.lower()]
        # No guessing when multiple distinct anatomical controls match.
        exact=[(name,c) for name,c in candidates if name.lower()==token]
        matches=exact if len(exact)==1 else candidates
        if len(matches)!=1:
            report["warnings"].append("Ambiguous/missing V4 morph for "+key+": "+
                                      ", ".join(n for n,_ in matches[:8]))
            continue
        name,c=matches[0];lo,hi=c["limits"]
        estimate=(value-neutral)/span
        result=round(max(lo,min(hi,estimate)),5)
        shape[name]=result
        report["observations"][key]={"morph":name,"value":result,"clamped":result!=round(estimate,5)}
    return shape,report
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--measurements",required=True);p.add_argument("--schema",required=True);p.add_argument("--out",required=True)
    a=p.parse_args()
    measures=json.loads(Path(a.measurements).read_text())
    schema=json.loads(Path(a.schema).read_text())
    shape,report=fit(measures,schema)
    out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
    (out/"fitted_shape.json").write_text(json.dumps({"shape":shape},indent=2)+"\n")
    (out/"fit_report.json").write_text(json.dumps({"approved":False,"method":"manual_landmark_ratio_linear_initialization","report":report},indent=2)+"\n")
    print(json.dumps(report))
if __name__=="__main__":main()
