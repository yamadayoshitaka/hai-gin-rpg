#!/usr/bin/env python3
"""Fail-closed photoreal source provenance gate; no synthetic-noise substitute."""
import argparse,hashlib,json
from pathlib import Path
p=argparse.ArgumentParser()
p.add_argument("--backlog",type=Path,required=True)
p.add_argument("--sources",type=Path,required=True)
p.add_argument("--lane",required=True)
a=p.parse_args()
backlog=json.loads(a.backlog.read_text())
items=[x for x in backlog["candidates"] if x["lane"]==a.lane]
assert items,"empty lane"
if not a.sources.is_file():
 raise SystemExit("PHOTOREAL_SOURCE_BLOCKED: verified source manifest missing; do not mass-produce synthetic GLBs")
data=json.loads(a.sources.read_text())
entries={x["candidateId"]:x for x in data.get("sources",[])}
for x in items:
 cid=x["proposedCandidateId"]
 row=entries.get(cid)
 if not row:raise SystemExit(f"PHOTOREAL_SOURCE_BLOCKED: no source for {cid}")
 if row.get("license") not in ("CC0-1.0","CC-BY-4.0"):
  raise SystemExit(f"PHOTOREAL_SOURCE_BLOCKED: unverified commercial license {cid}")
 if not row.get("sourceUrl") or not row.get("author"):
  raise SystemExit(f"PHOTOREAL_SOURCE_BLOCKED: missing attribution/provenance {cid}")
 for asset in row.get("files",[]):
  path=Path(asset["path"])
  if not path.is_file() or hashlib.sha256(path.read_bytes()).hexdigest()!=asset["sha256"]:
   raise SystemExit(f"PHOTOREAL_SOURCE_BLOCKED: missing or hash mismatch {cid} {path}")
 if not row.get("files"):raise SystemExit(f"PHOTOREAL_SOURCE_BLOCKED: no verified bytes {cid}")
print("PHOTOREAL_SOURCE_READY",a.lane,len(items))
