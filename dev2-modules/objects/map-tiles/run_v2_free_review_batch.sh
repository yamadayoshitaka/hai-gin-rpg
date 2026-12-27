#!/usr/bin/env bash
# Free bounded rendering/technical QA. Never grants photoreal approval.
set -euo pipefail
: "${V2_INPUT:?}" "${V2_OUTPUT:?}" "${V2_LANE:?}"
mkdir -p "$V2_OUTPUT"
max_attempts=5
for attempt in $(seq 1 "$max_attempts"); do
  export V2_RENDER_ATTEMPT="$attempt"
  blender -b -t 2 --python-exit-code 1 --python dev2-modules/objects/map-tiles/render_phase1_v2_evidence.py
  python3 dev2-modules/objects/map-tiles/v2_free_visual_qa.py \
    --evidence-dir "$V2_OUTPUT" --lane "$V2_LANE" \
    --output "$V2_OUTPUT/free-visual-qa.json"
  cp "$V2_OUTPUT/free-visual-qa.json" "$V2_OUTPUT/free-visual-qa-attempt-$attempt.json"
  if python3 - "$V2_OUTPUT/free-visual-qa.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
assert d["results"]
sys.exit(0 if all(x["status"]=="technical_pass_visual_judgment_required" for x in d["results"]) else 1)
PY
  then
    echo "TECHNICAL_PASS_ALL lane=$V2_LANE attempt=$attempt; PHOTOREAL_APPROVAL_PENDING"
    break
  fi
  echo "TECHNICAL_QA_RETRY lane=$V2_LANE attempt=$attempt; exposure-only render correction"
done
python3 dev2-modules/objects/map-tiles/v2_review_gate.py \
  --backlog dev2-modules/objects/map-tiles/phase1-v2-redesign-backlog.json \
  --evidence-dir "$V2_OUTPUT" --lane "$V2_LANE" \
  --output "$V2_OUTPUT/review-queue.json"
python3 dev2-modules/objects/map-tiles/create_v2_review_sheet.py \
  --evidence-dir "$V2_OUTPUT" --lane "$V2_LANE"
python3 - "$V2_OUTPUT/free-visual-qa.json" "$V2_OUTPUT/automated-screening-summary.json" <<'PY'
import json,sys
d=json.load(open(sys.argv[1]))
all_pass=all(x["status"]=="technical_pass_visual_judgment_required" for x in d["results"])
summary={"lane":d["lane"],"count":len(d["results"]),"technicalScreeningPassed":all_pass,
 "userVerificationRequired":True,"photorealApproved":False,"placementAllowed":False,
 "automatedReviewScope":"technical_image_diagnostics_only",
 "geometryOrMaterialAutomaticallyRepaired":False}
open(sys.argv[2],"w").write(json.dumps(summary,indent=2)+"\n")
print("V2_SCREENING",summary)
PY
