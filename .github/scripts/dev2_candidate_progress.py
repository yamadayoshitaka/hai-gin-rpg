#!/usr/bin/env python3
"""Read-only DEV2 candidate progress by ID and parallel workstream."""
import json
from collections import Counter
from pathlib import Path

root=Path("dev2-modules/objects")
items=json.loads((root/"registry.json").read_text(encoding="utf-8"))["items"]
def lane(x):
    s=(x["id"]+" "+x.get("name","")).lower()
    if x["id"] in ("FIELD_GUARDRAIL_HEWN_MODULAR_V2","NATURE_OAK_THICKET_BRANCHING_V2"):
        return "priority"
    if "tree" in s or any(k in s for k in ("grass","flower","forest","shrub","低木","広葉樹","針葉樹")):
        return "vegetation"
    if any(k in s for k in ("road","guardrail","rock","river","waterfall","shallows","街道","川","滝","浅瀬")):
        return "road_water"
    return "terrain"
rows=[]
for x in items:
    rev=int(x.get("photorealRevisionCycle") or 0)
    review=x.get("visualReview") or "unrecorded"
    imgs=x.get("reviewImages") or {}
    lod=x.get("candidateLodModels") or {}
    has_lod=all(k in lod for k in ("near","mid","far"))
    approved=x.get("approved") is True
    ready=x.get("registrationReady") is True
    # Evidence based. 60 is only provisional for the two documented isolated-view candidates.
    progress=90 if approved and ready else 60 if x["id"] in ("FIELD_GUARDRAIL_HEWN_MODULAR_V2","NATURE_OAK_THICKET_BRANCHING_V2") else 40 if has_lod else 20
    rows.append(dict(id=x["id"],name=x.get("name",""),lane=lane(x),percent=progress,
        visualReview=review,revision=f"{rev}/5",exhausted=rev>=5,
        imageLinks=len(imgs),lodRegistered=has_lod,approved=approved,
        registrationReady=ready,placementVerified=False))
summary=dict(total=len(rows),averageStagePercent=round(sum(x["percent"] for x in rows)/len(rows),1),
    lodRegistered=sum(x["lodRegistered"] for x in rows),
    pending=sum(x["visualReview"]=="pending" for x in rows),
    exhausted=sum(x["exhausted"] for x in rows),
    approved=sum(x["approved"] for x in rows),
    placementVerified=0,lanes=dict(Counter(x["lane"] for x in rows)))
out=Path("review-evidence/dev2-candidate-progress.json")
out.parent.mkdir(parents=True,exist_ok=True)
out.write_text(json.dumps({"summary":summary,"candidates":rows},ensure_ascii=False,indent=2),encoding="utf-8")
md=["# DEV2 全候補・工程別進捗（自動集計）","",
    "工程到達率は品質スコアではない。60%の先行候補は単体画像の合格水準のみ。正式承認・2D配置を推定しない。","",
    f"- 登録: {summary['total']}件 / LOD登録: {summary['lodRegistered']}件",
    f"- 画像審査待ち: {summary['pending']}件 / 5回上限: {summary['exhausted']}件（重複あり）",
    f"- 正式承認: {summary['approved']}件 / 正式2D配置確認: {summary['placementVerified']}件",
    f"- 暫定平均工程到達率: {summary['averageStagePercent']}%","",
    "|並列ライン|候補ID|工程%|回帰|画像状態|","|---|---|---:|---|---|"]
for x in sorted(rows,key=lambda r:(r["lane"],r["id"])):
    md.append(f"|{x['lane']}|{x['id']}|{x['percent']}%|{x['revision']}|{x['visualReview']}|")
Path("review-evidence/dev2-candidate-progress.md").write_text("\n".join(md)+"\n",encoding="utf-8")
print(json.dumps(summary,ensure_ascii=False))
