"""Prevent accidental sixth forest-floor photo research render and retain QA SHA evidence."""
import json
import re
from pathlib import Path

HERE=Path(__file__).resolve().parent
LEDGER=HERE/"photo_research_reviews.json"
SHA=re.compile(r"^[a-f0-9]{64}$")

def validate(path=LEDGER):
    data=json.loads(Path(path).read_text(encoding="utf-8"))
    assert data.get("schema")=="dev2-photo-pbr-human-qa-ledger-v1"
    assert data.get("category")=="forestfloor"
    assert data.get("assetId")=="PHOTO_PBR_RESEARCH_FORESTFLOOR_20261226"
    assert data.get("maxVisualRevisions")==5
    assert data.get("approved") is False and data.get("placementAllowed") is False
    attempts=data.get("attempts")
    assert isinstance(attempts,list) and 0<=len(attempts)<=5
    runs=set();models=set()
    for i,review in enumerate(attempts):
        assert review.get("revision")==i+1,"NONSEQUENTIAL_RESEARCH_REVISION"
        run=review.get("workflowRun")
        assert type(run) is int and run>0 and run not in runs,"DUPLICATE_RUN"
        runs.add(run)
        assert type(review.get("artifactId")) is int and review["artifactId"]>0
        assert review.get("result")=="rejected","UNAPPROVED_RESEARCH_ONLY"
        assert review.get("reviewedOn")=="2026-12-26"
        assert review.get("reviewer")=="ChatGPT actual Cycles image visual inspection"
        assert isinstance(review.get("reason"),str) and len(review["reason"])>=25
        sha=review.get("glbNearSha256")
        assert isinstance(sha,str) and SHA.fullmatch(sha) and sha not in models
        models.add(sha)
        for key in ("cyclesNearSha256","cyclesDetailSha256"):
            digest=review.get(key)
            assert (digest is None and key=="cyclesDetailSha256" and i<2) or (isinstance(digest,str) and SHA.fullmatch(digest)),"INVALID_REVIEW_RENDER_HASH"
    return data

def assert_can_generate(category,passes,path=LEDGER):
    if category!="forestfloor":return
    if passes not in (1,2):raise ValueError("ONLY_ONE_OR_TWO_RESEARCH_PASSES")
    current=len(validate(path)["attempts"])
    if current+passes>5:
        raise RuntimeError("FORESTFLOOR_PHOTO_RESEARCH_FIVE_REVISION_LIMIT:"+str(current)+"_prior_rejected")
    data=validate(path)
    if current==4:
        if data.get("fifthSourceReady") is not True:
            raise RuntimeError("FINAL_FOREST_REVISION_REQUIRES_VERIFIED_INDIVIDUAL_LEAF_PHOTO_ALPHA")
        evidence=data.get("fifthSourceEvidence")
        if not isinstance(evidence,dict) or evidence.get("license")!="CC0-1.0" or not SHA.fullmatch(str(evidence.get("alphaSha256",""))):
            raise RuntimeError("FIFTH_PHOTO_ALPHA_PROVENANCE_NOT_VERIFIED")
    print("FORESTFLOOR_REVIEW_BUDGET",current,"used,",5-current,"left; no visual approval implied")

if __name__=="__main__":
    data=validate()
    print("STRICT_PHOTO_RESEARCH_HISTORY",len(data["attempts"]),"/5 rejected; approval prohibited")
