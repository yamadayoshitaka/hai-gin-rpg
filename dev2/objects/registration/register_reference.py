"""Register an existing reference image in the DEV2 asset-transfer manifest."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from PIL import Image

FORMATS = {"PNG": (".png", "image/png"), "JPEG": (".jpg", "image/jpeg"),
           "WEBP": (".webp", "image/webp")}

def register(root, object_id, filename, source_name):
    root = Path(root).resolve()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,100}", object_id):
        raise ValueError("invalid object ID")
    if Path(filename).name != filename or filename in ("", ".", ".."):
        raise ValueError("invalid filename")
    relative = Path("references") / object_id / filename
    path = (root / relative).resolve()
    if not path.is_relative_to(root / "references" / object_id) or not path.is_file():
        raise ValueError("missing or unsafe reference file")
    payload = path.read_bytes()
    with Image.open(path) as image:
        extension, media = FORMATS[image.format]
        if path.suffix.lower() not in ({".jpg", ".jpeg"} if extension == ".jpg" else {extension}):
            raise ValueError("image format and suffix mismatch")
        if not (0 < image.width * image.height <= 64000000):
            raise ValueError("invalid image dimensions")
        image.verify()
    sha = hashlib.sha256(payload).hexdigest()
    manifest = root / "asset-transfer.json"
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if data.get("module") != "objects" or data.get("version") != 1:
        raise ValueError("unexpected manifest schema")
    entry = {"id": object_id + "_DETAIL", "assetId": object_id,
             "role": "reference-primary", "path": relative.as_posix(),
             "sourceName": source_name, "mediaType": media,
             "sizeBytes": len(payload), "sha256": sha}
    collisions = [x for x in data["files"] if x["id"] == entry["id"]
                  or x["path"] == entry["path"]
                  or (x["assetId"] == object_id and x["role"] == "reference-primary")]
    if collisions:
        if collisions == [entry]:
            return {"status": "unchanged", "entry": entry}
        raise ValueError("existing reference conflict: explicit revision required")
    data["files"].append(entry)
    temporary = manifest.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    temporary.replace(manifest)
    return {"status": "registered", "entry": entry}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("object_id")
    parser.add_argument("filename")
    parser.add_argument("--source-name", required=True)
    args = parser.parse_args()
    print(json.dumps(register(Path(__file__).resolve().parents[1],
                              args.object_id, args.filename, args.source_name),
                     ensure_ascii=False))

if __name__ == "__main__":
    main()
