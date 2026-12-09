"""Strict P489 ten-view input and per-lock correspondence preflight.
This stage does not fabricate 3D geometry from unverified local RGB paths.
All evidence is review-only until cameras and physical lock identities are validated.
"""
import argparse,base64,json,zlib,hashlib,math
from pathlib import Path
from collections import defaultdict
import numpy as np
VIEWS=("front","right_45","right","right_rear_45","back","left_rear_45","left","left_45","top","bottom")
def main():
    p=argparse.ArgumentParser()
    p.add_argument("measurements",type=Path);p.add_argument("reference",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--source",type=Path,default=None)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=True)
    d=json.loads(zlib.decompress(base64.b64decode(args.measurements.read_text())))
    ref=json.loads(args.reference.read_text())
    assert d["schema"]=="p489-ten-view-boundary-review-v1"
    assert d["source_sha256"]==ref["source"]["sha256"],"measurement/reference mismatch"
    source_verified=False
    if args.source and args.source.is_file():
        source_verified=hashlib.sha256(args.source.read_bytes()).hexdigest()==d["source_sha256"]
    reasons=[];per={};seen=set();groups=defaultdict(set);tracks_by_id={}
    missing=[v for v in VIEWS if v not in d["views"] or v not in d["masks"]]
    if missing:reasons.append("missing_required_views")
    for v in VIEWS:
        if v in missing:continue
        box=d["views"][v];w,h=box[2]-box[0],box[3]-box[1]
        m=d["masks"][v];assert m["size"]==[w,h]
        hair=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(m["hair_mask_zlib_b64"])),np.uint8))[:w*h].reshape(h,w).astype(bool)
        acc=np.unpackbits(np.frombuffer(zlib.decompress(base64.b64decode(m["accessory_mask_zlib_b64"])),np.uint8))[:w*h].reshape(h,w).astype(bool)
        assert not (hair&acc).any() and int(hair.sum())==m["hair_pixels"] and int(acc.sum())==m["accessory_pixels"]
        per[v]={"native_size":[w,h],"hair_pixels":int(hair.sum()),"accessory_pixels":int(acc.sum()),"paths":0,"stations":0,"edge_supported":0,"supported_rail_samples_outside_mask":0}
        for t in d["tracks"]:
            if t["view"]!=v:continue
            assert t["id"] not in seen;seen.add(t["id"]);tracks_by_id[t["id"]]=t
            n=t["station_count"];assert n>=130
            coords=np.frombuffer(zlib.decompress(base64.b64decode(t["coordinates_i16_halfpx_zlib_b64"])),dtype="<i2").reshape(n,3,2)*.5
            valid=np.unpackbits(np.frombuffer(base64.b64decode(t["confidence_bits_b64"]),np.uint8))[:n].astype(bool)
            assert valid.sum()==t["edge_supported"] and np.isfinite(coords).all()
            ij=np.rint(coords[valid]).astype(int)
            x,y=ij[:,:,0],ij[:,:,1];inside=(x>=0)&(x<w)&(y>=0)&(y<h)
            hit=inside&hair[np.clip(y,0,h-1),np.clip(x,0,w-1)]
            per[v]["supported_rail_samples_outside_mask"]+=int((~hit).sum())
            per[v]["paths"]+=1;per[v]["stations"]+=n;per[v]["edge_supported"]+=int(valid.sum())
            groups[t["semantic_group"]].add(v)
        per[v]["edge_supported_fraction"]=per[v]["edge_supported"]/max(1,per[v]["stations"])
    if any(min(v["native_size"])<512 for v in per.values()):reasons.append("native_resolution_below_512")
    if any(v["edge_supported_fraction"]<.90 for v in per.values()):reasons.append("uncertain_boundary_sections")
    if any(v["supported_rail_samples_outside_mask"]>0 for v in per.values()):reasons.append("candidate_rail_outside_foreground")
    if not d.get("view_orientation_verified"):reasons.append("view_orientation_unverified")
    orientations=d.get("observed_view_orientation",{})
    if orientations.get("right") and orientations.get("right")==orientations.get("left"):reasons.append("opposite_side_views_have_same_observed_orientation")
    if not source_verified:reasons.append("original_rgb_not_verified_in_ci")
    # Group names express similar visible structure, NOT identical physical
    # locks. A separate validated correspondence record is mandatory.
    matched=set()
    for c in d.get("same_lock_correspondences",[]):
        ids=c.get("track_ids",[])
        if not c.get("verified") or not c.get("evidence"):continue
        if not all(i in tracks_by_id for i in ids):continue
        if len({tracks_by_id[i]["view"] for i in ids})>=2:matched.update(ids)
    unresolved=sorted(set(tracks_by_id)-matched)
    if unresolved:reasons.append("same_lock_cross_view_correspondence_unresolved")
    reasons.append("calibrated_depth_not_available_in_measurement_schema")
    audit={"revision":"P489","stage":"measurement_preflight","source_hash_matches_registered_reference":True,"source_rgb_verified_in_ci":source_verified,"detected_views":list(per),"missing_required_views":missing,"per_view":per,"track_count":len(seen),"stations":sum(v["stations"] for v in per.values()),"edge_supported":sum(v["edge_supported"] for v in per.values()),"semantic_group_candidate_views":{k:sorted(v) for k,v in groups.items()},"same_lock_verified_track_count":len(matched),"unresolved_track_ids":unresolved,"observed_view_orientation":orientations,"review_only":True,"geometry_allowed":False,"geometry_generated":False,"quality_pass":False,"failure_reasons":reasons}
    (args.output/"audit.json").write_text(json.dumps(audit,indent=2))
    (args.output/"measurement_candidates.json").write_text(json.dumps(d,separators=(",",":")))
    print("P489_PREFLIGHT",json.dumps({k:v for k,v in audit.items() if k not in ("unresolved_track_ids",)}),flush=True)
    raise SystemExit("P489 preflight blocked: "+", ".join(reasons))
if __name__=="__main__":main()
