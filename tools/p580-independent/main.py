"""P580 independent Blender entry point. Source images only; no legacy imports."""
import argparse, json, sys, hashlib
from pathlib import Path

DIRECTIONS = ("front","back","left","right","top","bottom","front_left","front_right","back_left","back_right")
COUNTS = {"bald":16,"hair":20,"assy":24}

def validate(root):
    manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    cells = manifest["cells"]
    if len(cells) != 60 or len({c["id"] for c in cells}) != 60:
        raise ValueError("Exactly 60 unique cells required")
    from PIL import Image
    for group, count in COUNTS.items():
        selected = [c for c in cells if c["group"] == group]
        if len(selected) != count:
            raise ValueError("Invalid group count: " + group)
        if not set(DIRECTIONS).issubset({c.get("direction") for c in selected}):
            raise ValueError("Missing directions: " + group)
    for c in cells:
        path = (root / c["file"]).resolve()
        if not path.is_relative_to(root.resolve()):
            raise ValueError("Source outside input directory")
        with Image.open(path) as im:
            box = c.get("crop", [0,0,*im.size])
            x,y,r,b = box
            if not (0 <= x < r <= im.width and 0 <= y < b <= im.height):
                raise ValueError("Invalid crop: " + c["id"])
            if min(r-x,b-y) < 512:
                raise ValueError("Insufficient native cell resolution: " + c["id"])
        c["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return cells

def main():
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import bpy
    from PIL import Image
    import cv2
    import numpy as np
    parser = argparse.ArgumentParser()
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sr-model", type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    args.out.mkdir(parents=True, exist_ok=True)
    audit = {"releaseApproved":False,"stage":"input","blender":bpy.app.version_string}
    try:
        manifest_path = args.source / "manifest.json"
        review_only = not manifest_path.exists()
        if review_only:
            registration = json.loads((args.source / "registration_review.json").read_text())
            cells = registration["cells"]
            audit["registration"] = registration
            audit["review_only"] = True
        else:
            cells = validate(args.source)
        sr = cv2.dnn_superres.DnnSuperResImpl_create()
        sr.readModel(str(args.sr_model))
        sr.setModel("fsrcnn",4)
        audit["stage"] = "upscale"
        cache = args.out.parent / "p581-preprocess-cache"
        cache.mkdir(exist_ok=True)
        model_hash=hashlib.sha256(args.sr_model.read_bytes()).hexdigest()
        audit["preprocess_cache_hits"]=0
        for i,c in enumerate(cells):
            with Image.open(args.source / c["file"]) as im:
                im = im.convert("RGB")
                if "crop" in c:
                    im = im.crop(c["crop"])
                arr = np.asarray(im)
            native_h,native_w = arr.shape[:2]
            key=hashlib.sha256(arr.tobytes()+str(arr.shape).encode()+model_hash.encode()+b"fsrcnn-lanczos-4096-v1").hexdigest()
            cached=cache/(key+".png")
            if cached.exists():
                with Image.open(cached) as im:
                    arr=np.asarray(im.convert("RGB"))
                audit["preprocess_cache_hits"]+=1
            else:
                while max(arr.shape[:2]) < 1024:
                    arr = sr.upsample(arr)
                if max(arr.shape[:2]) < 2048:
                    arr = sr.upsample(arr)
                h,w = arr.shape[:2]
                scale = 4096/max(h,w)
                arr = cv2.resize(arr,(round(w*scale),round(h*scale)),interpolation=cv2.INTER_LANCZOS4)
                temporary=cached.with_suffix(".tmp")
                Image.fromarray(arr).save(temporary,format="PNG")
                temporary.replace(cached)
            target = args.out / ("%02d_source.png" % i)
            import shutil
            shutil.copyfile(cached,target)
            c["processed_file"] = str(target.resolve())
            sx,sy = arr.shape[1]/native_w,arr.shape[0]/native_h
            if "origin_px" in c:
                c["origin_px"] = [c["origin_px"][0]*sx,c["origin_px"][1]*sy]
            if "pixels_per_unit" in c:
                c["pixels_per_unit"] *= sx
        audit["cells"] = cells
        audit["stage"] = "preprocessing_complete"
        from p581_anchors import extract
        audit["common_registration"]=extract(cells,args.out/"common_registration.json")
        from p581_fit import fit
        audit["shared_facial_fit"]=fit(audit["common_registration"]["records"])
        (args.out/"shared_facial_fit.json").write_text(json.dumps(audit["shared_facial_fit"],indent=2))
        from p581_silhouette_fit import fit_hidden
        audit["hidden_calibration"]=fit_hidden(cells,audit["shared_facial_fit"])
        print("Hidden calibration:",json.dumps(audit["hidden_calibration"]),flush=True)
        from p581_review import review
        audit["calibration_review"]=review(cells,audit["common_registration"],audit["shared_facial_fit"],args.out/"calibration_review")
        if not audit["shared_facial_fit"].get("calibration_gate"):
            audit["quality_status"]="blocked_unverified_common_calibration"
            audit["stage"]="common_calibration"
            return
        if review_only:
            from masks import process
            audit["mask_failures"] = []
            audit["mask_passed"] = []
            for c in cells:
                target = args.out/"mask_review"/c["id"]
                target.mkdir(parents=True,exist_ok=True)
                with Image.open(c["processed_file"]) as im:
                    rgb = np.asarray(im.convert("RGB"))
                try:
                    process(rgb,target,head_outline=c["group"]=="bald" and c.get("geometry_reference",False))
                    audit["mask_passed"].append(c["id"])
                except ValueError as exc:
                    audit["mask_failures"].append({"id":c["id"],"error":str(exc)})
                    preview = Image.fromarray(rgb)
                    preview.thumbnail((1024,1024))
                    preview.save(target/"failed_source.jpg")
                print("Mask review:",c["id"],flush=True)
            audit["stage"] = "provisional_head"
            from head_preview import preview
            audit["preview_views"] = preview(cells,args.out)
            audit["stage"] = "source_review_complete"
            audit["releaseApproved"] = False
            audit["quality_status"] = "review_only_unverified"
            return
        from source_measure import load_views, measured_bounds
        from pipeline import reconstruct_head
        audit["stage"] = "head_measurement"
        selected = [c for c in cells if c["group"]=="bald" and c.get("geometry_reference")]
        views = load_views(selected,args.out/"source_measure")
        if len(views)!=10:
            raise ValueError("Ten calibrated bald geometry references required")
        bounds = measured_bounds(views)
        audit["head_bounds"] = bounds
        audit["stage"] = "head_reconstruction"
        checkpoint=args.out.parent/"p581-head-cache"
        checkpoint.mkdir(parents=True,exist_ok=True)
        digest=hashlib.sha256()
        for file in sorted(Path(__file__).resolve().parent.glob("*.py")):
            digest.update(file.name.encode()); digest.update(file.read_bytes())
        digest.update(manifest_path.read_bytes())
        digest.update(model_hash.encode())
        digest.update(bpy.app.version_string.encode())
        for c in cells: digest.update(c["sha256"].encode())
        key=digest.hexdigest()
        head_meta=checkpoint/(key+".head.json")
        if head_meta.is_file():
            report=json.loads(head_meta.read_text())
            audit["head_checkpoint_hit"]=True
        else:
            head,_,report = reconstruct_head(cells,args.out/"head",bounds)
            tmp=head_meta.with_suffix(".tmp")
            tmp.write_text(json.dumps(report))
            tmp.replace(head_meta)
            audit["head_checkpoint_hit"]=False
        audit["head_regression"] = report
        audit["stage"] = "head_candidate_complete"
        from source_mapping import map_inputs
        from assembly_pipeline import reconstruct_assembly
        from final_pipeline import finalize
        manifest = json.loads((args.source/"manifest.json").read_text(encoding="utf-8"))
        audit["stage"] = "source_mapping"
        all_views = load_views(cells,args.out/"all_measurements")
        anatomy,bundles,textures,neutral,expressions,assy = map_inputs(all_views,manifest)
        bpy.ops.object.select_all(action="SELECT")
        bpy.ops.object.delete(use_global=False)
        audit["stage"] = "assembly"
        allowed = [tuple(p) for p in manifest.get("allowed_contacts",[])]
        blend=checkpoint/(key+".blend")
        meta=checkpoint/(key+".json")
        if blend.is_file() and meta.is_file():
            saved=json.loads(meta.read_text())
            if hashlib.sha256(blend.read_bytes()).hexdigest()!=saved["blend_sha256"]:
                raise ValueError("Assembly checkpoint checksum mismatch")
            bpy.ops.wm.open_mainfile(filepath=str(blend.resolve()))
            objects={n:bpy.data.objects[objname] for n,objname in saved["objects"].items()}
            assembly_audit=saved["audit"]
            audit["assembly_checkpoint_hit"]=True
        else:
            objects,assembly_audit = reconstruct_assembly(anatomy,bundles,textures,allowed,args.out/"assembly")
            bpy.ops.wm.save_as_mainfile(filepath=str(blend.resolve()))
            tmp=meta.with_suffix(".tmp")
            tmp.write_text(json.dumps({"objects":{n:o.name for n,o in objects.items()},"audit":assembly_audit,"blend_sha256":hashlib.sha256(blend.read_bytes()).hexdigest()}))
            tmp.replace(meta)
            audit["assembly_checkpoint_hit"]=False
        audit.update(assembly_audit)
        audit["source_gate"] = True
        audit["local_shape_gate"] = False
        audit["local_shape_evidence"] = {"part_regression": assembly_audit.get("part_regression",{}), "neck_gate": assembly_audit.get("neck_gate",False), "face_parts_gate": assembly_audit.get("face_parts_gate",False), "hair_parts_gate": assembly_audit.get("hair_parts_gate",False)}
        audit["stage"] = "motion_inputs"
        # These inputs must be derived from the newly generated topology.
        # Never import vertex indices or displacement arrays from a legacy model.
        from motion_inputs import derive
        part_indices,hair_specs = derive(objects,bundles)
        finalize(objects,neutral,expressions,part_indices,hair_specs,list(expressions),
                 assy,allowed,audit,args.out/"final",radius=.012,max_shift=.015,speech_cues=manifest.get("speech_cues"))
    except Exception as exc:
        audit["error"] = str(exc)
        raise
    finally:
        (args.out / "audit.json").write_text(json.dumps(audit,ensure_ascii=False,indent=2),encoding="utf-8")

if __name__ == "__main__":
    main()
