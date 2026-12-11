"""P557: rebuild a candidate-only registry for all twelve current characters.
Immutable P503/P516/P527/P528 slot contract. Never overwrite native packages
or claim semantic approval from a crop's filename, hashes, or silhouette IoU.
The manually observed direction corrections below were reviewed from P545
source preview images, not character-specific geometry measurements.
"""
import argparse,io,json,hashlib,tempfile,zipfile
from pathlib import Path
from PIL import Image,ImageDraw
from p545_current_reference_quality import prepare,catalog,load,dump,sha,ROOT,TOOLS,CHARACTERS

# Legacy P516 uses +90 degrees for left_profile (nose points image-left).
# P527 uses -90 degrees for right (nose points image-right), etc.
VIEWS={
 "bald":{"front":0,"left_profile":90,"right_profile":-90,"back":180,"left_45":45,"right_45":-45,"top":"elevation+90","bottom":"elevation-90"},
 "hair":{"front":0,"right_45":-45,"right":-90,"right_rear_45":-135,"back":180,"left_rear_45":135,"left":90,"left_45":45,"top":"elevation+90","bottom":"elevation-90"},
 "assy":{"front":0,"right_45":-45,"right":-90,"back":180,"left":90,"left_45":45,"top":"elevation+90","bottom":"elevation-90"}
}
# Each entry records the observed source slot and reassigned target.
# Holding a duplicate does not discard the original bytes.
SWAPS={
 "lucia":[("bald/left_profile","bald/right_profile"),("assy/right","assy/left")],
 "grad":[("assy/right","assy/left")],
 "iris":[("assy/right_45","assy/left_45")]
}
HOLDS={
 "lucia":{"bald/right_45":"same nose-left oblique as bald/left_45","assy/right_45":"same nose-left oblique as assy/left_45","hair/right_45":"hair-only oblique appears same facing as left_45; cannot certify angle","hair/right":"hair-only sides require direction relabel review","hair/left":"hair-only sides require direction relabel review","hair/right_rear_45":"rear side direction unresolved","hair/left_rear_45":"rear side direction unresolved"},
 "garan":{"assy/left":"same nose-right profile as assy/right","assy/right_45":"same nose-left oblique as assy/left_45"},
 "grad":{"assy/right_45":"same nose-left oblique as assy/left_45","bald/front":"source crop contains adjacent panel/crop mismatch","bald/left_profile":"adjacent panel and clipped head","bald/right_profile":"adjacent panel and clipped head","bald/back":"crop and alpha artifacts","bald/left_45":"adjacent panel/crop mismatch","bald/right_45":"crop mismatch","bald/top":"crop mismatch; resegment from full sheet"},
 "iris":{"assy/right":"same nose-left profile as assy/left"}
}
# The source-preview sheet shows garan, elne, grad hair alpha artifacts.
# Do not confuse segmentation loss with a source direction confirmation.
HAIR_REVIEW={"garan","elne","grad","lucia"}
# Additional alternate candidate crops from currently transferred REVIEW
# integrated sheet 01, visually identified from P546 full sheet preview.
# These are tentative source crops, NOT replacements of an approved original.
# Coordinates normalized from the preview's actual image rectangle.
def box(x0,y0,x1,y1):
    return [(x0-6)/737,(y0-29)/491,(x1-6)/737,(y1-29)/491]
EXTRA={
 "lucia":[
  ("bald/right_45","review/lucia/integrated_01.webp",box(372,63,417,121),"nose-right oblique, alternate integrated source"),
  ("assy/right_45","review/lucia/integrated_01.webp",box(329,329,370,382),"nose-right oblique, alternate integrated source")
 ]
}


def restore_successful_registration(c,out,contract,full,pointer):
    # An explicit character-specific SOURCE choice, not a new geometry algorithm.
    # Verify the exact source trees against the successful P528 snapshot.
    import base64,subprocess
    asset=ROOT/c;root=asset/"three-sheet-v1"
    def git_object(p):
        return subprocess.check_output(["git","rev-parse","HEAD:"+str(p)],text=True).strip()
    for p,key in [(root/"p503-native","native_tree_sha"),(root/"hair-source-v2","hair_registration_tree_sha"),(root/"expression_landmarks.json","expression_landmarks_blob_sha"),(asset/"source.webp","identity_blob_sha")]:
        assert git_object(p)==pointer[key],("successful source object changed",str(p))
    parts=sorted((root/"p503-native").glob("part-*.b64"));assert parts
    raw=base64.b64decode("".join(p.read_text().strip() for p in parts),validate=True)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        assert z.testzip() is None
        m=json.loads(z.read("candidate_manifest.json"))
        assert m["character"]==c and m["identity_sha256"]==sha((asset/"source.webp").read_bytes())
        assert set(m["slots"])==set(full) and len(full)==pointer["expected_slots"]
        entries={}
        for k,(stage,slot) in full.items():
            rec=m["slots"][k];rel=Path(rec["path"]);assert not rel.is_absolute() and ".." not in rel.parts
            b=z.read(str(rel));assert sha(b)==rec["sha256"],k
            with Image.open(io.BytesIO(b)) as im:
                assert im.format=="PNG" and list(im.size)==rec["native_size"],k
                im.load()
            sid=slot["id"]
            entries[k]={"slot":k,"expected_camera":VIEWS[stage].get(sid),"expected_part_or_expression":None if sid in VIEWS[stage] else sid,"allow_absent":slot["allow_absent"],"state":"RESTORED_SUCCESSFUL_NATIVE_SOURCE","record":rec,"source_run_id":pointer["successful_run_id"],"semantic_approved":False,"geometry_approved":False}
        for stage,st in contract["sheets"].items():
            specs=st["slots"];cols=4 if stage=="bald" else (5 if stage=="hair" else 6);W,H=240,266
            sheet=Image.new("RGB",(W*cols,H*((len(specs)+cols-1)//cols)),(28,32,38));d=ImageDraw.Draw(sheet)
            for i,slot in enumerate(specs):
                k=stage+"/"+slot["id"];entry=entries[k];rec=entry["record"];ox=i%cols*W;oy=i//cols*H
                d.text((ox+5,oy+3),k+" | "+str(entry["expected_camera"]),fill="white")
                pic=Image.open(io.BytesIO(z.read(rec["path"]))).convert("RGBA");pic.thumbnail((W-10,H-50))
                sheet.paste(pic,(ox+(W-pic.width)//2,oy+22),pic)
                d.text((ox+5,oy+H-25),"P528 RESTORED / "+str(rec["native_size"]),fill=(180,220,190))
            sheet.save(out/(stage+"_60slot_review.jpg"),quality=94)
    summary={"character":c,"revision":"P559","status":"SUCCESSFUL_NATIVE_REGISTRATION_RESTORED","source_scope":"explicit_successful_P528_source_restore","contract_slots":len(full),"assigned_candidates":len(entries),"by_stage":{k:sum(x.startswith(k+"/") for x in entries) for k in contract["sheets"]},"missing_or_held_required":0,"optional_pending":0,"package_sha256":sha(raw),"source_run_id":pointer["successful_run_id"],"source_commit":pointer["source_commit"],"source_objects_verified":True,"new_transfer_excluded":True,"semantic_approval_newly_claimed":False,"geometry_started":False,"releaseApproved":False}
    dump(out/"candidate_registry.json",{"character":c,"schema":"p559-restored-native-slot-registration-v1","active_source":pointer,"entries":entries,"package_sha256":sha(raw),"geometry_allowed":False})
    dump(out/"summary.json",summary)
    print("P559_RESTORED",json.dumps(summary,ensure_ascii=False),flush=True)


def main():
    a=argparse.ArgumentParser();a.add_argument("--out",type=Path,required=True);a.add_argument("--character",choices=CHARACTERS,required=True);x=a.parse_args()
    c=x.character;out=x.out;out.mkdir(parents=True,exist_ok=True)
    contract=load(TOOLS/"templates/three-sheet-v1/manifest.json")
    full={stage+"/"+v["id"]:(stage,v) for stage,s in contract["sheets"].items() for v in s["slots"]}
    assert len(full)==60
    active=ROOT/c/"active-source-registration.json"
    if active.exists():
        pointer=load(active)
        assert pointer["character"]==c and pointer["selection"]=="restore_successful_native_package"
        restore_successful_registration(c,out,contract,full,pointer)
        return
    private=c=="asshi"
    with tempfile.TemporaryDirectory(prefix="p557-") as td:
        tmp=Path(td);m,r=prepare(c,tmp/"input")
        selected=json.loads(json.dumps(m["slots"],ensure_ascii=False))
        if not private:
            old=load(ROOT/"current-reference-p545"/c/"source_manifest.json")
            assert old["character"]==c and old["slots"]==selected,"current source provenance changed"
        # Re-read exact decoded current crop bytes; no old stage fallback.
        for k,rec in selected.items():
            assert sha((tmp/"input"/rec["path"]).read_bytes())==rec["sha256"],k
        assigned={k:{"record":v,"original_slot":k,"review_state":"CANDIDATE_SEMANTIC_PENDING"} for k,v in selected.items()}
        for p,q in SWAPS.get(c,[]):
            assert p in assigned and q in assigned,(c,p,q)
            assigned[p],assigned[q]=assigned[q],assigned[p]
            assigned[p]["review_state"]=assigned[q]["review_state"]="DIRECTION_REASSIGNED_VISUAL_CANDIDATE"
        held={}
        for k,why in HOLDS.get(c,{}).items():
            if k in assigned:
                held[k]={**assigned.pop(k),"reason":why}
        alt={}
        archives=catalog()
        for k,member,b,why in EXTRA.get(c,[]):
            assert k not in assigned
            matches=[(ar,z,rs[member]) for ar,z,rs in archives if member in rs]
            assert len(matches)==1
            ar,z,rec=matches[0];assert rec["character"]==c and rec["status"]=="review"
            raw=z.read(member);assert sha(raw)==rec["sha256"]
            with Image.open(io.BytesIO(raw)) as im:
                w,h=im.size;bb=[round(v*d) for v,d in zip(b,(w,h,w,h))]
                assert 0<=bb[0]<bb[2]<=w and 0<=bb[1]<bb[3]<=h
                crop=im.convert("RGB").crop(tuple(bb))
            p=tmp/"alternate"/(k+".png");p.parent.mkdir(parents=True,exist_ok=True);crop.save(p)
            rr={"path":str(p.relative_to(tmp)),"sha256":sha(p.read_bytes()),"native_size":list(crop.size),"kind":"silhouette","source_archive":ar["path"],"archive_sha256":ar["sha256"],"source_member":member,"member_sha256":rec["sha256"],"crop_box":bb,"semantic_review_required":True}
            alt[k]={"record":rr,"original_slot":None,"review_state":"ALTERNATE_CROP_REVIEW_REQUIRED","reason":why}
        for _,z,_ in archives:z.close()
        # Full slot-by-slot registry, directions and camera conventions
        # from the old successful pipeline. Missing stays missing.
        entries={}
        for k,(stage,slot) in full.items():
            sid=slot["id"]
            obj={"slot":k,"expected_camera":VIEWS[stage].get(sid),"expected_part_or_expression":None if sid in VIEWS[stage] else sid,"allow_absent":slot["allow_absent"],"state":"MISSING_OPTIONAL_UNCONFIRMED" if slot["allow_absent"] else "MISSING_REQUIRED","semantic_approved":False,"geometry_approved":False}
            if k in assigned:
                obj.update(assigned[k]);obj["state"]=obj["review_state"]
                if stage=="hair" and c in HAIR_REVIEW:obj["alpha_recheck_required"]=True
            elif k in held:
                obj.update(state="HELD_INVALID_OR_AMBIGUOUS",held=held[k])
            if k in alt:
                obj["alternate"]=alt[k]
            entries[k]=obj
        counts={stage:sum(k.startswith(stage+"/") for k in assigned) for stage in contract["sheets"]}
        summary={"character":c,"revision":"P557","status":"CANDIDATE_REGISTRY_REBUILT_NOT_APPROVED","source_scope":"two_current_transfer_archives_review_only","contract_slots":len(full),"old_mapped":len(selected),"assigned_candidates":len(assigned),"by_stage":counts,"held_count":len(held),"visually_reassigned_count":2*len(SWAPS.get(c,[])),"alternate_review_count":len(alt),"missing_or_held_required":sum(k not in assigned and not s["allow_absent"] for k,(_,s) in full.items()),"optional_pending":sum(k not in assigned and s["allow_absent"] for k,(_,s) in full.items()),"unmapped_current_review_sheet_count":len(r["unmapped_review_sheets"]),"held_older_stage_count":len(r["older_stage_cells_held"]),"approved":0,"geometry_started":False,"legacy_package_overwritten":False,"releaseApproved":False,"private_images_persisted":False}
        if not private:
            dump(out/"candidate_registry.json",{"character":c,"schema":"p557-current-slot-candidates-v1","contract":str(TOOLS/"templates/three-sheet-v1/manifest.json"),"contract_sha256":sha((TOOLS/"templates/three-sheet-v1/manifest.json").read_bytes()),"source_scope":summary["source_scope"],"entries":entries,"unmapped_current_review_sheets":r["unmapped_review_sheets"],"held_older_stage_cells":r["older_stage_cells_held"],"geometry_allowed":False})
            # All 60 cells, including empty and quarantined slots. Source crop
            # previews use raw PNG, not the previous possibly damaged alpha.
            for stage,st in contract["sheets"].items():
                specs=st["slots"];cols=4 if stage=="bald" else (5 if stage=="hair" else 6)
                W,H=240,266;sheet=Image.new("RGB",(W*cols,H*((len(specs)+cols-1)//cols)),(28,32,38));d=ImageDraw.Draw(sheet)
                for i,s in enumerate(specs):
                    k=stage+"/"+s["id"];obj=entries[k];ox=i%cols*W;oy=i//cols*H
                    d.text((ox+5,oy+3),k+" | "+str(obj["expected_camera"] if obj["expected_camera"] is not None else ""),fill="white")
                    item=assigned.get(k) or alt.get(k) or held.get(k)
                    if item:
                        p=(tmp/item["record"]["path"]) if item is alt.get(k) else (tmp/"input"/item["record"]["path"])
                        pic=Image.open(p).convert("RGB");pic.thumbnail((W-10,H-56))
                        sheet.paste(pic,(ox+(W-pic.width)//2,oy+22))
                    label=obj["state"]
                    if k in alt:label="ALTERNATE REVIEW (not assigned)"
                    d.text((ox+5,oy+H-27),label,fill=(255,185,80) if k not in assigned else (180,220,190))
                    if item:d.text((ox+5,oy+H-13),str(item["record"]["native_size"]),fill="white")
                sheet.save(out/(stage+"_60slot_review.jpg"),quality=94)
        dump(out/"summary.json",summary)
        print("P557_REGISTRY",json.dumps(summary,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
