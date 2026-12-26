#!/usr/bin/env python3
"""Create review-only Markdown queue from existing candidate images; never approve."""
import json
from pathlib import Path
from urllib.parse import quote

ROOT=Path("dev2-modules/objects")
REGISTRY=ROOT/"registry.json"
BASE="https://raw.githubusercontent.com/yamadayoshitaka/hai-gin-rpg/dev2-objects/dev2-modules/objects/"
def main():
    items=json.loads(REGISTRY.read_text(encoding="utf-8"))["items"]
    rows=[x for x in items if x.get("id","").startswith("NATURE_REBUILD_")
          and x.get("status")=="candidate" and x.get("approved") is not True]
    lines=["# DEV2 未承認自然候補・実画像レビュー待ち一覧","",
           "この一覧は候補画像の目視審査用。ファイルの存在は写実合格を意味しない。","",
           f"対象候補: {len(rows)} 件。品質基準緩和・修正回数リセット・承認・配置・公開は行わない。",""]
    for row in sorted(rows,key=lambda x:x["id"]):
        oid=row["id"]
        cycle=row.get("photorealRevisionCycle",0)
        review=row.get("visualReview","unknown")
        lines.extend([f"## {oid}",f"- 状態: {review} / 修正回数: {cycle}/5",
                      f"- 品質ゲート: {json.dumps(row.get('qualityReview',{}),ensure_ascii=False)}"])
        for lod,rel in (row.get("reviewImages") or {}).items():
            if not isinstance(rel,str) or not rel:continue
            url=BASE+quote(rel,safe="/")
            lines.append(f"- {lod}: [実画像]({url})")
        model=row.get("candidateModel")
        if isinstance(model,str) and model:
            lines.append(f"- [GLB候補]({BASE+quote(model,safe='/')})")
        lines.append("")
    out=Path("review-evidence/nature-review-queue.md")
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text("\n".join(lines),encoding="utf-8")
    print(f"REVIEW_QUEUE_CREATED candidates={len(rows)} path={out}")
if __name__=="__main__":main()
