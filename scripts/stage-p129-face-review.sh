#!/usr/bin/env bash
set -euo pipefail
dst="$1/assets/face-review/p129"
mkdir -p "$dst"
hash=4fbdd0dc95bacb5f700837552686fe462d8c92d40cada7691e105c8db0ccd913
audit=27a78dca6437b17a41de8d6be0691e3f59e1dacb6d5c4737c0cc2220b3e49fa7
if ! (cd "$dst" && printf '%s  %s\n%s  %s\n' "$hash" Shion_P129_REVIEW.glb "$audit" audit.json | sha256sum -c --status); then
  gh release download p129-viewer-review --repo "$GITHUB_REPOSITORY" --pattern Shion_P129_REVIEW.glb --pattern audit.json --dir "$dst" --clobber
fi
(cd "$dst" && printf '%s  %s\n%s  %s\n' "$hash" Shion_P129_REVIEW.glb "$audit" audit.json | sha256sum -c -)
