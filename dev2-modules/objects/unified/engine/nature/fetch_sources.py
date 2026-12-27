"""Fetch and verify official ambientCG CC0 input maps. No procedural substitutes."""
import argparse
import concurrent.futures
import hashlib
import io
import json
import pathlib
import re
import time
import urllib.error
import urllib.request
import zipfile
from PIL import Image

HERE = pathlib.Path(__file__).resolve().parent
MAX_ARCHIVE = 32_000_000
MAX_MAP = 12_000_000
MAPS = {"color": "_Color.jpg", "normal": "_NormalGL.jpg",
        "roughness": "_Roughness.jpg", "height": "_Displacement.jpg",
        "opacity": "_Opacity.jpg", "emission": "_Emission.jpg"}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def source_url(asset):
    if not re.fullmatch(r"[A-Za-z]+[0-9]+", asset):
        raise ValueError("INVALID_CC0_ASSET_ID")
    return f"https://ambientcg.com/get?file={asset}_1K-JPG.zip"


def required_maps(asset):
    # LeafSet030 is a verified photographic leaf atlas, not a terrain height source.
    return {"color", "normal", "roughness", "opacity"} if asset == "LeafSet030" else {"color", "normal", "roughness", "height"}


def verify_source(folder, asset):
    """Cache entries are untrusted until provenance, all map digests and images verify."""
    data = json.loads((folder / "source.json").read_text())
    if (data.get("asset") != asset or data.get("license") != "CC0-1.0"
            or data.get("source") != source_url(asset)
            or not re.fullmatch(r"[0-9a-f]{64}", str(data.get("archiveSha256", "")))):
        raise ValueError("UNVERIFIED_CC0_SOURCE")
    if asset == "LeafSet030" and data["archiveSha256"] != "8a1930f98e3888ac6f8ec3e45da1a04adab0a397c74cb6e59cf044009a7a1854":
        raise ValueError("LEAF_ATLAS_ARCHIVE_CHANGED_REQUIRES_REVIEW")
    images = data["images"]
    if not required_maps(asset) <= images.keys() or not images.keys() <= MAPS.keys():
        raise ValueError("MISSING_OR_UNKNOWN_PBR_MAPS")
    for kind, row in images.items():
        if row.get("file") != kind+".jpg":
            raise ValueError("INVALID_SOURCE_MAP_PATH")
        p = folder / row["file"]
        if p.stat().st_size > MAX_MAP or digest(p) != row["sha256"]:
            raise ValueError("PBR_SOURCE_DIGEST_MISMATCH")
        with Image.open(p) as im:
            if list(im.size) != row["dimensions"] or min(im.size) < 512:
                raise ValueError("PBR_SOURCE_DIMENSION_MISMATCH")
            im.verify()
    return data


def prepare_lods(folder, data):
    data["lodImages"] = {}
    for lod, res in [("near", 1024), ("mid", 512), ("far", 256)]:
        dest = folder / "lod" / lod
        dest.mkdir(parents=True, exist_ok=True)
        images = {}
        for key, row in data["images"].items():
            if key == "height":
                continue
            with Image.open(folder / row["file"]) as im:
                im.thumbnail((res, res), Image.Resampling.LANCZOS)
                p = dest / row["file"]
                im.convert("RGB" if key in ("color","normal","emission") else "L").save(
                    p, quality=93 if key=="normal" else 91, subsampling=0)
                images[key] = {"file": str(p.relative_to(folder)), "sha256": digest(p), "dimensions": list(im.size)}
        data["lodImages"][lod] = images
    (folder / "source.json").write_text(json.dumps(data, indent=2)+"\n")
    return data


def download(asset):
    url = source_url(asset)
    req = urllib.request.Request(url, headers={"User-Agent": "SilverReign-DEV2-Nature/2.0"})
    print(f"CC0_SOURCE_START asset={asset} url={url}", flush=True)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=35) as response:
                data = response.read(MAX_ARCHIVE+1)
            if len(data)>MAX_ARCHIVE or not data.startswith(b"PK\x03\x04"):
                raise ValueError("INVALID_CC0_ARCHIVE")
            return data
        except (TimeoutError, urllib.error.URLError, ConnectionError) as exc:
            print(f"{asset} download attempt {attempt+1}/3 failed: {exc}", flush=True)
            if attempt==2:
                raise RuntimeError(f"{asset}: authentic CC0 PBR source unreachable; no procedural fallback allowed") from exc
            time.sleep(3*(attempt+1))


def fetch(asset, root):
    folder = root / asset
    folder.mkdir(parents=True, exist_ok=True)
    if (folder/"source.json").exists():
        try:
            data = verify_source(folder, asset)
        except (OSError, ValueError, KeyError, TypeError) as exc:
            print("CC0_CACHE_REJECTED", asset, str(exc), flush=True)
        else:
            print("CC0_CACHE_VERIFIED", asset, flush=True)
            return prepare_lods(folder, data)
    content = download(asset)
    maps = {}
    with zipfile.ZipFile(io.BytesIO(content)) as z:
        for key, suffix in MAPS.items():
            matches = [i for i in z.infolist() if not i.is_dir() and pathlib.Path(i.filename).name.startswith(asset+"_") and i.filename.endswith(suffix)]
            if not matches and key not in required_maps(asset):
                continue
            if len(matches)!=1 or not 1024<=matches[0].file_size<=MAX_MAP:
                raise ValueError(f"{asset}: missing/duplicate/invalid {key}")
            raw = z.read(matches[0])
            with Image.open(io.BytesIO(raw)) as im:
                im.load()
                if min(im.size)<512:
                    raise ValueError(f"{asset}: {key} under-resolution")
                dims = list(im.size)
            path = folder/(key+".jpg")
            path.write_bytes(raw)
            maps[key] = {"file":path.name, "sha256":digest(path), "dimensions":dims}
    data = {"asset":asset, "source":source_url(asset), "assetPage":f"https://ambientcg.com/a/{asset}",
            "license":"CC0-1.0", "licenseUrl":"https://docs.ambientcg.com/license/",
            "archiveSha256":hashlib.sha256(content).hexdigest(), "images":maps}
    (folder/"source.json").write_text(json.dumps(data,indent=2)+"\n")
    data = verify_source(folder, asset)
    print("CC0_SOURCE_VERIFIED", asset, flush=True)
    return prepare_lods(folder, data)


def recipe_sources(recipe):
    return [recipe["source"], *recipe.get("additionalSources", [])]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", type=pathlib.Path, required=True)
    p.add_argument("--recipes", type=pathlib.Path, default=HERE/"recipes.json")
    p.add_argument("--keys", nargs="*")
    args = p.parse_args()
    recipes = json.loads(args.recipes.read_text())
    keys = set(args.keys if args.keys is not None else recipes["revisionKeys"])
    known = {r["key"] for r in recipes["items"]}
    if not keys or not keys<=known:
        raise ValueError(f"Invalid/empty recipe keys: {sorted(keys-known)}")
    sources = sorted({asset for r in recipes["items"] if r["key"] in keys for asset in recipe_sources(r)})
    print(f"Downloading {len(sources)} sources for {len(keys)} recipes: {sorted(keys)}", flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda asset:fetch(asset,args.output),sources))
    (args.output/"manifest.json").write_text(json.dumps(results,indent=2)+"\n")


if __name__ == "__main__":
    main()
