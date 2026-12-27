"""Isolate per-recipe failures; export only complete, validated evidence folders."""
import json
import os
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent


def write_report(path, report):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(report, indent=2) + "\n")
    temp.replace(path)


def execute(keys, run_asset, report_path, requested=None):
    report = {"state": "BUILD_IN_PROGRESS", "requested": requested or keys, "eligible": keys,
              "generatedCandidateCount": 0, "visualApprovedCount": 0, "assets": []}
    write_report(report_path, report)
    for key in keys:
        try:
            run_asset(key)
        except Exception as exc:
            report["assets"].append({"key": key, "state": "FAILED", "error": str(exc)})
            print("ASSET_FAILED", key, exc, flush=True)
        else:
            report["assets"].append({"key": key, "state": "VALIDATED_UNAPPROVED"})
            report["generatedCandidateCount"] += 1
        write_report(report_path, report)
    report["state"] = ("BUILD_VALIDATED_UNAPPROVED" if len(keys) == report["generatedCandidateCount"]
                       else "BUILD_PARTIAL_FAILURE" if report["generatedCandidateCount"]
                       else "BUILD_FAILED")
    write_report(report_path, report)
    return report


def main():
    from PIL import Image
    from stage_candidates import validate
    temp = Path(os.environ["RUNNER_TEMP"])
    recipes = {r["key"]: r for r in json.loads((HERE / "recipes.json").read_text())["items"]}
    keys = os.environ["NATURE_KEYS"].split()
    if not keys or len(set(keys)) != len(keys) or not set(keys) <= recipes.keys():
        raise ValueError("INVALID_KEY_SELECTION")
    valid = temp / "nature-review-valid"
    valid.mkdir(exist_ok=True)
    env = dict(os.environ, NODE_PATH=str(temp / "validator/node_modules"))

    def run_asset(key):
        work = temp / "nature-review-work" / key
        work.mkdir(parents=True, exist_ok=False)
        if os.environ.get("NATURE_SOURCE_PREPARED")!="1":
            subprocess.run(["python", "-u", str(HERE / "fetch_sources.py"), "--output", str(temp / "nature-pbr"), "--keys", key], check=True, timeout=460)
        subprocess.run(["blender", "-b", "-t", "2", "--python-exit-code", "1", "--python", str(HERE / "build_nature_blender.py"), "--", "--sources", str(temp / "nature-pbr"), "--output", str(work), "--render-size", "400", "--samples", "48", "--keys", key], check=True, timeout=900)
        subprocess.run(["node", str(HERE / "validate_glb.cjs"), str(work), key], check=True, env=env, timeout=180)
        folder = work / key
        for lod in ("near", "mid", "far", "near-opposite", "near-detail"):
            source = folder / (lod + ".png")
            with Image.open(source) as im:
                if im.size != (400, 400):
                    raise ValueError(f"INVALID_RENDER_SIZE {source}")
                im.convert("RGB").save(source.with_suffix(".jpg"), "JPEG", quality=93)
        validate(folder, recipes[key])
        # Same-filesystem atomic rename: only complete folders enter artifact upload.
        folder.replace(valid / key)

    report = execute(keys, run_asset, Path("regression-report/candidate-result.json"),
                     json.loads(Path("regression-report/candidate-preflight.json").read_text())["requested"])
    if report["state"] != "BUILD_VALIDATED_UNAPPROVED":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
