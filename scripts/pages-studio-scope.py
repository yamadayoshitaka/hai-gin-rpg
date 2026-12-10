#!/usr/bin/env python3
import re
import sys
PATTERN = re.compile(r"(?:body-action-studio\.html|glb-viewer\.html|equipment-studio\.html|object-list\.html|src/(?:hero-master-v781\.js|face-reference-p19\.mjs|face-regression-p19\.js|garan-facial-groom-v7916\.js|male-layered-hair-v7913\.js|male-groom-profiles-v7914\.mjs|cast-face-(?:design-v779\.mjs|model-v779\.js)|body-demographic-rig-v3\.js|body-motion-refinement-v4\.mjs|body-speech-v4\.js|original-body-motion-v2\.mjs|equipment-studio-(?:rig\.js|catalog\.mjs|design\.mjs)|job-combat-motion-v5\.mjs|face-aging-v5\.js|swordswoman-hair-v56\.js|swordsman-regression-v53\.mjs|swordsman-quality-v60\.mjs|swordsman-arena-v64\.js|swordsman-arena-stage-v68\.js|arena-(?:encounter-v75\.mjs|enemy-lod\.js|ground-detail\.js|world-interactions\.js|terrain-material\.js|techniques\.mjs|magic-catalog\.mjs|simulation-v76\.mjs|crowd-audio\.mjs)|building-structure\.js|building-floor-navigation\.js|castle-upper-rooms\.js|object-catalog\.js|shared-stage-assets\.js|tree-seasons\.js)|assets/equipment-studio/(?:[^/]+\.glb|design-v774-manifest\.json)|qa/(?:p10-male-face\.cjs|hero-master-v781\.cjs|cast-wardrobe-v778\.cjs|swordsman-arena-v64\.cjs|v773-quality-performance\.cjs|body-action-studio-smoke\.cjs|equipment-studio\.test\.mjs|job-combat-motion-v5\.test\.mjs|swordsman-quality-v60\.cjs|swordsman-quality-v61-hair\.cjs|swordsman-quality-v60\.test\.mjs|pages-approved-story-image-relay\.test\.py)|docs/(?:p10-male-face-v7918|equipment-studio-v1|body-action-studio-v5|swordsman-quality-v60)\.md|scripts/build-swordsman-(?:equipment-v2|design-v774)\.mjs|scripts/prepare-pages-site\.py|scripts/pages-studio-scope\.py|scripts/pages-delta-overlay\.py|\.github/workflows/(?:publish-pages|p10-face-qa|swordsman-quality-v60|v773-candidate-qa)\.yml)")
FACE_DELTA = frozenset({
    "glb-viewer.html", "src/face-reference-p19.mjs", "src/face-regression-p19.js", "src/hero-master-v781.js", "src/garan-facial-groom-v7916.js",
    "src/male-layered-hair-v7913.js", "src/male-groom-profiles-v7914.mjs",
    "src/cast-face-design-v779.mjs", "src/cast-face-model-v779.js",
    "qa/p10-male-face.cjs", "docs/p10-male-face-v7918.md",
    ".github/workflows/p10-face-qa.yml", ".github/workflows/publish-pages.yml",
    "scripts/pages-studio-scope.py"
})
def face_only(paths):
    return "glb-viewer.html" in paths and set(paths) <= FACE_DELTA
VIEWER_DELTA = frozenset({"face-regression-viewer.html","scripts/pages-studio-scope.py","scripts/pages-delta-overlay.py",".github/workflows/publish-pages.yml"})
def viewer_only(paths):
    return "face-regression-viewer.html" in paths and set(paths) <= VIEWER_DELTA
AUTHORING_REMOTE_PREFIXES=("assets/face-jobs/","tools/face-reconstruction/templates/")
AUTHORING_WORKFLOWS=frozenset({".github/workflows/face-regression-v16-delta.yml",".github/workflows/heroine-template-export.yml",".github/workflows/p287-image-blender.yml",".github/workflows/p298-character-batch.yml"})
PROFILE_FILES=frozenset({"data/character-system/README.md","data/character-system/character-profile-master.json"})
AUTHORING_DOCS=frozenset({"tools/face-reconstruction/IMAGE_TEMPLATE.md","tools/face-reconstruction/SKILL.md"})
def authoring_remote(path):
    return path.startswith(AUTHORING_REMOTE_PREFIXES)
def authoring_code(path):
    return path in AUTHORING_WORKFLOWS or bool(re.fullmatch(r"tools/face-reconstruction/(?:p284_image_intake|p287_blender_references|p287_bridge|p298_batch)\.py",path))
def studio_only(paths):
    return bool(paths) and all(PATTERN.fullmatch(p) or authoring_remote(p) or authoring_code(p) or p in PROFILE_FILES or p == "data/arena-magic-catalog-v1.json" or p in AUTHORING_DOCS or p in {"face-reconstruction-scheme.html", "face-regression-viewer.html"} for p in paths)
if __name__ == "__main__":
    if len(sys.argv)>1 and sys.argv[1]=="--self-test":
        assert studio_only(["body-action-studio.html","assets/equipment-studio/chest.glb"])
        assert not studio_only(["body-action-studio.html","scripts/build-neutral-face-v121.py"])
        assert not studio_only(["src/game-core-flow.js"])
        assert studio_only(["src/arena-encounter-v75.mjs","src/arena-world-interactions.js","src/object-catalog.js","scripts/pages-delta-overlay.py"])
        assert studio_only(["src/arena-simulation-v76.mjs","body-action-studio.html","src/arena-magic-catalog.mjs","data/arena-magic-catalog-v1.json"])
        assert not studio_only(["src/arena-unreviewed.js"])
        assert not studio_only(["assets/generated/neutral-face-v121.glb"])
        assert studio_only(['.github/workflows/v773-candidate-qa.yml','qa/v773-quality-performance.cjs'])
        assert studio_only(list(FACE_DELTA))
        assert face_only(list(FACE_DELTA))
        assert not face_only(list(FACE_DELTA)+["body-action-studio.html"])
        assert not face_only(["src/hero-master-v781.js"])
        assert studio_only(["face-reconstruction-scheme.html","tools/face-reconstruction/SKILL.md"])
        assert not studio_only(["tools/face-reconstruction/unknown.py"])
        assert not studio_only([])
        assert studio_only(["body-action-studio.html","face-regression-viewer.html","assets/face-jobs/iris/P285_iris_materials.zip","tools/face-reconstruction/templates/commander-female/01_bald.webp","data/character-system/character-profile-master.json",".github/workflows/p298-character-batch.yml"])
        assert not studio_only(["body-action-studio.html","assets/characters/runtime.glb"])
        assert studio_only(list(VIEWER_DELTA))
        assert viewer_only(list(VIEWER_DELTA))
        assert not viewer_only(["face-regression-viewer.html","glb-viewer.html"])
        print("PASS studio scope")
    else:
        paths = [p for p in sys.stdin.read().splitlines() if p]
        print("true" if (viewer_only(paths) if "--viewer-only" in sys.argv else face_only(paths) if "--face-only" in sys.argv else studio_only(paths)) else "false")
