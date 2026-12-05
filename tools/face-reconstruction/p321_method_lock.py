"""Fail-closed P245 source provenance and actual Blender entrypoint.
Never execute p321_blender.py as a substitute for a missing original pipeline.
The reference URL is user-supplied, not proof of viewed video content.
"""
import hashlib, json, os, runpy, sys
from pathlib import Path

ROOT = Path.cwd().resolve()
OUT = ROOT / os.environ.get("FACE_OUTPUT", "work/p321")
LOCK = ROOT / os.environ.get("P245_METHOD_LOCK", "tools/face-reconstruction/p245-original/method-lock.json")
REF = "https://www.youtube.com/watch?v=EVMbcXb9b6s"
STAGES = ("P224_contour_constrained_surface", "P235_visibility_weighted_projection",
          "P236_independent_parts_and_groom", "P238_texture_and_hair",
          "P241_anatomical_neutral", "P244_eyelid_reconstruction",
          "P245_jaw_viseme_expression_regression")
AUDIT = OUT / "audit.json"

def audit(**changes):
    OUT.mkdir(parents=True, exist_ok=True)
    a = json.loads(AUDIT.read_text()) if AUDIT.exists() else {}
    a.update(changes)
    AUDIT.write_text(json.dumps(a, indent=2, ensure_ascii=False))
    return a

def require(cond, message):
    if not cond:
        raise RuntimeError(message)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def verified_file(base, item):
    p = (base / item["path"]).resolve()
    require(p.is_relative_to(base), "source path outside locked directory")
    require(p.is_file() and p.suffix == ".py", "missing original code: " + str(p))
    require(digest(p) == item.get("sha256"), "source hash mismatch: " + str(p))
    return p

def preflight():
    source = ROOT / os.environ.get("FACE_SOURCE", "assets/face-jobs/lucia/lucia_sheet.png")
    require(source.is_file(), "missing sole input")
    require(LOCK.is_file(), "P245 original source manifest missing")
    m = json.loads(LOCK.read_text())
    require(m.get("reference_url") == REF, "reference URL mismatch")
    require(m.get("status") == "verified_original_pipeline", "P245 original production code not fully recovered; alternate P321 method forbidden")
    require(m.get("donor_mesh_allowed") is False and m.get("extra_image_api_allowed") is False, "invalid input policy")
    base = LOCK.parent.resolve()
    files = m.get("sources", {})
    require(set(STAGES).issubset(files), "incomplete original stage provenance")
    for stage in STAGES:
        item = files[stage]
        require(bool(item.get("origin")), "missing original provenance: " + stage)
        verified_file(base, item)
    entry = verified_file(base, m["entrypoint"])
    audit(method_reference=REF, method_lock_verified=True, original_sources=files,
          input_sha256=digest(source), p245_exact_code_recovered=True,
          processing_complete=False, quality_pass=False, releaseApproved=False)
    return entry

def gate():
    preflight()
    a = json.loads(AUDIT.read_text())
    require(a.get("processing_complete") is True, "production pipeline did not finish")
    require(a.get("p245_method_verified") is True, "actual P245 method verification missing")
    gates = a.get("quality_gates", {})
    needed = ("calibration_certified", "real_render_iou_90", "real_render_boundary_f1_90",
              "feature_match_independent", "anatomy_and_collision", "full_action_combinations", "visual_review", "glb_reimport")
    require(all(gates.get(x) is True for x in needed), "quality gates missing or failed: " + str([x for x in needed if gates.get(x) is not True]))
    for f in ("REVIEW.glb", "REVIEW.blend", "integrated_review.jpg", "action_review.jpg", "source_overlay_review.jpg"):
        require((OUT/f).is_file() and (OUT/f).stat().st_size > 0, "missing output: " + f)
    audit(status="quality_pass", quality_pass=True, releaseApproved=False)

def main():
    args = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:]
    mode = args[0] if args else "preflight"
    try:
        if mode == "gate":
            gate()
        else:
            entry = preflight()
            if mode == "build":
                import bpy
                # Run only a hash-locked, recovered Blender-compatible production entrypoint.
                sys.path.insert(0, str(entry.parent))
                sys.argv = [str(entry)]
                runpy.run_path(str(entry), run_name="__main__")
            elif mode != "preflight":
                raise ValueError("unknown mode")
    except Exception as e:
        audit(status="blocked_or_failed", error=str(e), quality_pass=False, releaseApproved=False)
        print("P245 METHOD LOCK:", e, flush=True)
        raise SystemExit(2)

if __name__ == "__main__":
    main()
