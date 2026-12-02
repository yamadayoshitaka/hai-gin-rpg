#!/usr/bin/env bash
set -euo pipefail
dst="$1/assets/face-review/p130"
mkdir -p "$dst"
hash=6d4c24c9b576c7d38d94e26b58784e6eeb4387dd3db5446d4bfa9c10fe5fac73
if ! (cd "$dst" && printf '%s  %s\n' "$hash" Shion_P130_REVIEW.glb | sha256sum -c --status && test -s audit.json); then
  gh release download p130-viewer-review --repo "$GITHUB_REPOSITORY" --pattern Shion_P130_REVIEW.glb --pattern audit.json --dir "$dst" --clobber
fi
(cd "$dst" && printf '%s  %s\n' "$hash" Shion_P130_REVIEW.glb | sha256sum -c -)
python3 - "$dst" <<'PY'
import json,sys
from pathlib import Path
a=json.loads((Path(sys.argv[1])/'audit.json').read_text())
assert a['assets']['REVIEW']['sha256']=='6d4c24c9b576c7d38d94e26b58784e6eeb4387dd3db5446d4bfa9c10fe5fac73'
assert a['releaseApproved'] is False
PY
