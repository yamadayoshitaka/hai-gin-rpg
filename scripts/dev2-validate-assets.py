"""Validate transferable assets of any DEV2 module before integration/publish."""
import argparse
import hashlib
import json
import re
from pathlib import Path, PurePosixPath

def validate(root):
    root = Path(root).resolve()
    count = 0
    for manifest in sorted(root.glob("*/asset-transfer.json")):
        module = manifest.parent
        data = json.loads(manifest.read_text(encoding="utf-8"))
        if data.get("version") != 1 or data.get("module") != module.name:
            raise ValueError(f"{manifest}: incorrect version/module")
        seen_ids, seen_paths = set(), set()
        for entry in data["files"]:
            asset_id, name = entry["id"], entry["path"]
            rel = PurePosixPath(name)
            if (not isinstance(asset_id, str) or not asset_id or not name
                or rel.is_absolute() or ".." in rel.parts or "\\" in name
                or rel.as_posix() != name or name == "."):
                raise ValueError(f"{manifest}: invalid id/path {name!r}")
            if asset_id in seen_ids or name in seen_paths:
                raise ValueError(f"{manifest}: duplicate id or path {name}")
            seen_ids.add(asset_id)
            seen_paths.add(name)
            path = module / rel
            if not path.resolve().is_relative_to(module.resolve()) or not path.is_file():
                raise ValueError(f"{manifest}: missing or unsafe file {name}")
            digest = hashlib.sha256()
            with path.open("rb") as stream:
                for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                    digest.update(chunk)
            if path.stat().st_size != entry["sizeBytes"] or digest.hexdigest() != entry["sha256"]:
                raise ValueError(f"{manifest}: size/hash mismatch {name}")
            if not re.fullmatch(r"[a-zA-Z0-9.+-]+/[a-zA-Z0-9.+-]+", entry["mediaType"]):
                raise ValueError(f"{manifest}: invalid mediaType")
            if not entry["assetId"] or not entry["role"]:
                raise ValueError(f"{manifest}: empty assetId/role")
            count += 1
    return count

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", nargs="?", default="dev2")
    args = parser.parse_args()
    print(f"Validated {validate(args.root)} transferred assets")
