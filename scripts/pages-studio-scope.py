#!/usr/bin/env python3
import re
import sys
PATTERN = re.compile(r"(?:body-action-studio\.html|glb-viewer\.html|equipment-studio\.html|object-list\.html|src/(?:cast-priority-face-(?:model-v780\.js|design-v780\.mjs)|cast-face-(?:design-v779\.mjs|model-v779\.js)|body-demographic-rig-v3\.js|body-motion-refinement-v4\.mjs|body-speech-v4\.js|original-body-motion-v2\.mjs|equipment-studio-(?:rig\.js|catalog\.mjs|design\.mjs)|job-combat-motion-v5\.mjs|face-aging-v5\.js|swordswoman-hair-v56\.js|swordsman-regression-v53\.mjs|swordsman-quality-v60\.mjs|swordsman-arena-v64\.js|swordsman-arena-stage-v68\.js|arena-(?:encounter-v75\.mjs|enemy-lod\.js|ground-detail\.js|world-interactions\.js|terrain-material\.js|techniques\.mjs|simulation-v76\.mjs|crowd-audio\.mjs)|building-structure\.js|building-floor-navigation\.js|castle-upper-rooms\.js|object-catalog\.js|shared-stage-assets\.js|tree-seasons\.js)|assets/equipment-studio/(?:[^/]+\.glb|design-v774-manifest\.json)|qa/(?:cast-priority-six-v780\.cjs|cast-wardrobe-v778\.cjs|swordsman-arena-v64\.cjs|v773-quality-performance\.cjs|body-action-studio-smoke\.cjs|equipment-studio\.test\.mjs|job-combat-motion-v5\.test\.mjs|swordsman-quality-v60\.cjs|swordsman-quality-v61-hair\.cjs|swordsman-quality-v60\.test\.mjs|pages-approved-story-image-relay\.test\.py)|docs/(?:equipment-studio-v1|body-action-studio-v5|swordsman-quality-v60)\.md|scripts/build-swordsman-(?:equipment-v2|design-v774)\.mjs|scripts/prepare-pages-site\.py|scripts/pages-studio-scope\.py|scripts/pages-delta-overlay\.py|\.github/workflows/(?:publish-pages|swordsman-quality-v60|v773-candidate-qa)\.yml)")
def studio_only(paths):
    return bool(paths) and all(PATTERN.fullmatch(p) for p in paths)
if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--self-test":
        assert studio_only(["body-action-studio.html","assets/equipment-studio/chest.glb"])
        assert not studio_only(["body-action-studio.html","scripts/build-neutral-face-v121.py"])
        assert not studio_only(["src/game-core-flow.js"])
        assert studio_only(["src/arena-encounter-v75.mjs","src/arena-world-interactions.js","src/object-catalog.js","scripts/pages-delta-overlay.py"])
        assert studio_only(["src/arena-simulation-v76.mjs","body-action-studio.html"])
        assert not studio_only(["src/arena-unreviewed.js"])
        assert not studio_only(["assets/generated/neutral-face-v121.glb"])
        assert studio_only(['.github/workflows/v773-candidate-qa.yml','qa/v773-quality-performance.cjs'])
        assert not studio_only([])
        print("PASS studio scope")
    else:
        paths = [p for p in sys.stdin.read().splitlines() if p]
        print("true" if studio_only(paths) else "false")
