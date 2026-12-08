"""Fail-closed final face quality gate and isolated registry publishing helper.
No synthetic quality pass: evidence must come from actual production validators.
"""
import argparse, hashlib, json, os, re, shutil, struct, sys, time, urllib.request
from pathlib import Path

REGISTRY = Path("face-registry/manifest.json")
# Transport chunks stay below GitHub per-file limits; the model has no 100 MB quality gate.
CHUNK_BYTES = 48 * 1024 * 1024
SINGLE_FILE_BYTES = 90 * 1024 * 1024
RAW = "https://raw.githubusercontent.com/yamadayoshitaka/hai-gin-rpg/face-viewer-registry/"
REQUIRED = ("source_gate", "four_view_geometry_gate", "face_parts_gate",
            "hair_geometry_gate", "closed_mouth_gate", "audio_alignment_gate",
            "expression_transition_gate", "glb_reimport_gate", "viewer_motion_gate")

def load(p):
    try:
        d = json.loads(Path(p).read_text())
        return d if isinstance(d, dict) else {}
    except (OSError, ValueError):
        return {}

def digest(p):
    h = hashlib.sha256()
    with Path(p).open("rb") as f:
        for b in iter(lambda: f.read(1024*1024), b""):
            h.update(b)
    return h.hexdigest()

def inspect_glb(p):
    p = Path(p)
    size = p.stat().st_size
    if not 20 <= size <= 0xffffffff:
        raise ValueError("GLB outside intrinsic unsigned 32-bit format length")
    with p.open("rb") as f:
        magic, version, length = struct.unpack("<4sII", f.read(12))
        n, kind = struct.unpack("<I4s", f.read(8))
        if magic != b"glTF" or version != 2 or length != size or kind != b"JSON" or n > size-20:
            raise ValueError("invalid GLB header")
        d = json.loads(f.read(n))
        while f.tell() < size:
            n, kind = struct.unpack("<I4s", f.read(8))
            if n > size-f.tell() or n % 4:
                raise ValueError("invalid GLB chunk")
            f.seek(n, 1)
    meshes, animations = len(d.get("meshes", [])), len(d.get("animations", []))
    if not meshes or not animations or not any(a.get("channels") for a in d["animations"]):
        raise ValueError("missing mesh or animation channels")
    return {"sha256": digest(p), "bytes": size, "meshes": meshes, "animations": animations}

def gate(args):
    audit = load(args.audit)
    intake = load(args.intake)
    production = load(args.production)
    result = {"character": args.character, "version": args.version,
              "run_id": os.environ.get("GITHUB_RUN_ID"), "commit": os.environ.get("GITHUB_SHA"),
              "quality_pass": False, "failures": [], "checks": {}}
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    def check(name, passed):
        result["checks"][name] = bool(passed)
        if not passed:
            result["failures"].append(name)
    try:
        result["model"] = inspect_glb(args.glb)
    except (OSError, ValueError, struct.error) as e:
        result["model_error"] = str(e)
    model = result.get("model", {})
    sha = model.get("sha256")
    check("glb_structure", bool(sha))
    # Review-only P425/P426 data cannot masquerade as production approval.
    check("formal_36_cell_intake",
          intake.get("formal_pass_count") == 36 and intake.get("blender_allowed") is True
          and production.get("generation_allowed") is True
          and production.get("accepted_cells") == 36
          and bool(production.get("source_sha256"))
          and production.get("source_sha256") == intake.get("source_sha256"))
    check("actual_pipeline_completed", audit.get("p444_full_pipeline", {}).get("completed") is True)
    check("face_visual_quality", audit.get("p444_face_tests", {}).get("automatic_visual_pass") is True
          and audit.get("p444_full_pipeline", {}).get("visual_approval") is True)
    motion = audit.get("p444_motion_tests", {})
    check("hair_motion_clearance", all(motion.get(k) is True for k in
          ("nonzero_motion", "sampled_clearance_pass", "continuous_clearance_verified", "expression_frames_available")))
    # Validators must record explicit measured pass and bind to the exact final GLB
    # and input source. Missing validators, empty evidence or stale hashes fail.
    for name in REQUIRED:
        ev = audit.get(name, {})
        check(name, isinstance(ev, dict) and ev.get("passed") is True
              and bool(sha) and ev.get("glb_sha256") == sha
              and bool(production.get("source_sha256"))
              and ev.get("source_sha256") == production.get("source_sha256")
              and isinstance(ev.get("evidence"), dict) and bool(ev["evidence"]))
    result["quality_pass"] = not result["failures"]
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    if result["quality_pass"]:
        dest = out.parent / "review.glb"
        shutil.copyfile(args.glb, dest)
        if digest(dest) != sha:
            raise RuntimeError("copy hash mismatch")
    print(json.dumps(result, ensure_ascii=False))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.write("approved=" + str(result["quality_pass"]).lower() + "\n")
    return 0

def prepare(args):
    report = load(args.report)
    if report.get("quality_pass") is not True or report.get("failures") != []:
        raise ValueError("quality approval missing")
    if report.get("run_id") != os.environ.get("GITHUB_RUN_ID") or report.get("commit") != os.environ.get("GITHUB_SHA"):
        raise ValueError("candidate is not bound to this run and commit")
    if report.get("character") != args.character or report.get("version") != args.version:
        raise ValueError("candidate target mismatch")
    if not re.fullmatch(r"[a-z0-9_-]+", args.character) or not re.fullmatch(r"P[0-9]+", args.version):
        raise ValueError("invalid target")
    required = set(REQUIRED) | {"glb_structure", "formal_36_cell_intake", "actual_pipeline_completed", "face_visual_quality", "hair_motion_clearance"}
    if any(report.get("checks", {}).get(k) is not True for k in required):
        raise ValueError("missing quality evidence")
    actual = inspect_glb(args.glb)
    if actual != report.get("model"):
        raise ValueError("candidate differs from audited GLB")
    root = Path(args.registry_root)
    manifest = root / REGISTRY
    data = load(manifest)
    if data.get("schema") != 1 or not isinstance(data.get("characters"), dict):
        raise ValueError("unexpected registry schema")
    old = data["characters"].get(args.character, {})
    if old and not re.fullmatch(r"P[0-9]+", old.get("version", "")):
        raise ValueError("invalid existing version")
    if old and int(old["version"][1:]) > int(args.version[1:]):
        raise ValueError("refusing version rollback")
    if old and old["version"] == args.version and old.get("sha256") != actual["sha256"]:
        raise ValueError("version already assigned to different bytes; increment version")
    if old and old.get("releaseApproved") is True:
        raise ValueError("refusing to replace formally released asset in review publisher")
    rel = "face-registry/models/" + args.character + "/review.glb"
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    parts_dir = target.parent / "review-parts"
    item = dict(actual, path=rel, version=args.version,
        filename=args.character+"_"+args.version+"_REVIEW.glb", releaseApproved=False)
    if actual["bytes"] <= SINGLE_FILE_BYTES:
        shutil.copyfile(args.glb, target)
        if digest(target) != actual["sha256"]:
            raise ValueError("copied GLB hash mismatch")
        if parts_dir.exists():
            shutil.rmtree(parts_dir)
    else:
        # Content-addressed chunk paths; no lossy transformation or compression.
        if target.exists():
            target.unlink()
        if parts_dir.exists():
            shutil.rmtree(parts_dir)
        folder = parts_dir / actual["sha256"]
        folder.mkdir(parents=True)
        parts = []
        h = hashlib.sha256()
        total = 0
        with Path(args.glb).open("rb") as f:
            for i, b in enumerate(iter(lambda: f.read(CHUNK_BYTES), b"")):
                part = folder / ("part-%04d.bin" % i)
                part.write_bytes(b)
                h.update(b)
                total += len(b)
                parts.append({"path": part.relative_to(root).as_posix(),
                              "bytes": len(b), "sha256": digest(part)})
        if total != actual["bytes"] or h.hexdigest() != actual["sha256"]:
            raise ValueError("split GLB hash mismatch")
        item["parts"] = parts
    data["characters"][args.character] = item
    manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True)+"\n")
    print("Registry candidate verified", rel, actual)

def verify(args):
    report = load(args.report)
    for attempt in range(8):
        try:
            suffix = "?run="+str(os.environ.get("GITHUB_RUN_ID"))+"&attempt="+str(attempt)
            with urllib.request.urlopen(RAW+str(REGISTRY)+suffix, timeout=20) as r:
                item = json.load(r)["characters"][args.character]
            expected = report["model"]
            if item["version"] != args.version or item["releaseApproved"] is not False or any(item[k]!=v for k,v in expected.items()):
                raise ValueError("remote manifest differs")
            if item["path"] != "face-registry/models/"+args.character+"/review.glb":
                raise ValueError("unexpected remote path")
            h = hashlib.sha256()
            n = 0
            parts = item.get("parts")
            if parts is None:
                parts = [{"path":item["path"], "bytes":expected["bytes"], "sha256":expected["sha256"]}]
            elif not isinstance(parts, list) or not parts:
                raise ValueError("invalid remote parts")
            else:
                prefix = "face-registry/models/"+args.character+"/review-parts/"+expected["sha256"]+"/"
                for i, part in enumerate(parts):
                    if part["path"] != prefix+("part-%04d.bin" % i) or not 0 < part["bytes"] <= CHUNK_BYTES:
                        raise ValueError("invalid part path or size")
            for part in parts:
                ph = hashlib.sha256()
                pn = 0
                with urllib.request.urlopen(RAW+part["path"]+suffix, timeout=60) as r:
                    for b in iter(lambda:r.read(1024*1024), b""):
                        h.update(b); ph.update(b); n += len(b); pn += len(b)
                if pn != part["bytes"] or ph.hexdigest() != part["sha256"]:
                    raise ValueError("remote part differs")
            if n != expected["bytes"] or h.hexdigest() != expected["sha256"]:
                raise ValueError("remote GLB differs")
            print("PUBLIC_REGISTRY_HASH_VERIFIED", item["path"], h.hexdigest())
            return
        except (OSError, ValueError, KeyError) as e:
            print("Remote verification attempt", attempt+1, str(e))
            if attempt < 7:
                time.sleep(8)
    raise RuntimeError("public registry verification failed")

def main():
    p=argparse.ArgumentParser()
    p.add_argument("mode", choices=["gate", "prepare", "verify"])
    p.add_argument("--character", required=True)
    p.add_argument("--version", required=True)
    p.add_argument("--audit")
    p.add_argument("--intake")
    p.add_argument("--production")
    p.add_argument("--glb")
    p.add_argument("--output")
    p.add_argument("--report")
    p.add_argument("--registry-root")
    a=p.parse_args()
    return {"gate":gate,"prepare":prepare,"verify":verify}[a.mode](a)

if __name__ == "__main__":
    sys.exit(main())
