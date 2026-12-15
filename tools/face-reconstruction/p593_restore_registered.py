"""P593 restore existing original references without identity substitution.
Only archived adopted sheets are used. Native source dimensions stay unchanged.
A restore result is not a geometry/profile/voice approval.
"""
import argparse, json, tempfile
from pathlib import Path
from p545_current_reference_quality import prepare, load, dump, sha, ROOT

def restore(character, out):
    out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="p593-original-") as td:
        work=Path(td)
        m,report=prepare(character,work)
        assert m["character"]==character
        assert m["slots"], "no source cells found"
        # Restoration checks byte integrity, not complete geometry eligibility.
        missing=report["missing_nonoptional"]
        duplicates=report["duplicates"]
        published=ROOT/"current-reference-p545"/character/"source_manifest.json"
        if published.exists():
            assert load(work/"candidate_manifest.json")==load(published), "selected source changed"
        moved=ROOT/character/"three-sheet-v1/p592-original-input"
        if moved.exists():
            assert load(moved/"candidate_manifest.json")==load(work/"candidate_manifest.json")
        for key,r in m["slots"].items():
            src=work/r["path"]
            assert src.resolve().is_relative_to(work.resolve())
            assert sha(src.read_bytes())==r["sha256"]
            assert r["source_member"].split("/")[1]==character
            if moved.exists():
                f=moved/r["path"]
                assert sha(f.read_bytes())==r["sha256"], key
                src=f
            # Personal-photo-derived mob remains archive-only. Do not publish crops.
            if character!="asshi":
                dest=out/r["path"]
                dest.parent.mkdir(parents=True,exist_ok=True)
                dest.write_bytes(src.read_bytes())
                assert sha(dest.read_bytes())==r["sha256"]
        if character!="asshi":
            dump(out/"candidate_manifest.json",load(work/"candidate_manifest.json"))
        summary={"character":character,"verified_cells":len(m["slots"]),
                 "by_stage":report["by_stage"],"native_512_diagnostic_only":True,
                 "optional_missing":len(report["optional_missing_pending_confirmation"]),
                 "missing_required_count":len(missing),
                 "duplicate_count":len(duplicates),
                 "required_slot_coverage_complete":not missing and not duplicates,
                 "exact_registered_copy":moved.exists(),
                 "originals_reused":True,"generated_images":0,
                 "private_images_persisted":False,"geometry_approved":False,
                 "status":"REGISTERED_ORIGINALS_RESTORED_WITH_GAPS" if missing or duplicates else "REGISTERED_ORIGINALS_RESTORED"}
        if character!="asshi":
            summary["missing_required"]=missing
            summary["duplicates"]=duplicates
        dump(out/"restore_summary.json",summary)
        print(json.dumps(summary,ensure_ascii=False),flush=True)

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--character",required=True,choices=["altea","garan","lucia","asshi"])
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    restore(a.character,a.out)
