"""Download allowlisted, scanned CC0 ground materials for DEV2 candidate-only rendering.

Uses ambientCG official 1K JPG ZIP; no paid services, no registry updates.
"""
import argparse
import hashlib
import io
import json
import re
import urllib.request
import urllib.error
import time
import zipfile
from datetime import datetime, timezone
from pathlib import Path

ASSETS = {
    "grassland": "Ground037",   # green moss, grass and damp earth; surface photogrammetry
    "road": "Ground103",        # natural soil; surface photogrammetry
    "rock": "Ground091",        # grey gravel/ground; surface photogrammetry
    "forestfloor": "Ground053", # forest leaves; surface photogrammetry
}
CHANNELS = {"baseColor": r"_Color\.(?:jpg|jpeg)$",
            "normal": r"_NormalGL\.(?:jpg|jpeg)$",
            "roughness": r"_Roughness\.(?:jpg|jpeg)$"}
MAX_ZIP_BYTES = 30_000_000
MAX_IMAGE_BYTES = 12_000_000
USER_AGENT = "SilverReign-DEV2/1.0 (https://github.com/yamadayoshitaka/hai-gin-rpg; CC0 game asset validation)"


def fetch(category, dest):
    if category not in ASSETS:
        raise ValueError("CATEGORY_NOT_ALLOWLISTED")
    asset = ASSETS[category]
    source_url = "https://ambientcg.com/view?id=" + asset
    zip_url = "https://ambientcg.com/get?file=" + asset + "_1K-JPG.zip"
    # Retry transport failures only. Never manufacture PBR maps or relax license checks.
    stream = None
    for attempt in range(1,4):
        req = urllib.request.Request(zip_url,headers={"User-Agent":USER_AGENT})
        try:
            with urllib.request.urlopen(req,timeout=55) as response:
                stream=io.BytesIO()
                while True:
                    block=response.read(65536)
                    if not block:break
                    if stream.tell()+len(block)>MAX_ZIP_BYTES:raise ValueError("ZIP_OVER_MAX_BYTES")
                    stream.write(block)
            stream.seek(0)
            break
        except urllib.error.HTTPError as error:
            if error.code not in (429,500,502,503,504) or attempt==3:raise
            print("CC0_SOURCE_RETRY_HTTP",asset,error.code,attempt,flush=True)
        except (urllib.error.URLError,TimeoutError,ConnectionResetError) as error:
            if attempt==3:raise
            print("CC0_SOURCE_RETRY_TRANSPORT",asset,str(error),attempt,flush=True)
        time.sleep(attempt*2)
    if stream is None:raise RuntimeError("CC0_SOURCE_UNAVAILABLE")
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    maps = {}
    with zipfile.ZipFile(stream) as z:
        for channel, pattern in CHANNELS.items():
            candidates = [info for info in z.infolist()
                          if not info.is_dir()
                          and Path(info.filename).name.startswith(asset + "_")
                          and re.search(pattern, Path(info.filename).name, re.IGNORECASE)]
            if len(candidates) != 1:
                raise ValueError("PHOTO_PBR_CHANNEL_MISSING_OR_DUPLICATE:" + channel +
                                 ":" + ",".join(i.filename for i in z.infolist()))
            info = candidates[0]
            if info.file_size < 1024 or info.file_size > MAX_IMAGE_BYTES:
                raise ValueError("INVALID_IMAGE_SIZE:" + channel)
            payload = z.read(info)
            if not payload.startswith(b"\xff\xd8\xff"):
                raise ValueError("EXPECTED_JPEG:" + channel)
            name = asset + "_" + channel + ".jpg"
            (dest / name).write_bytes(payload)
            maps[channel] = {"file": name, "sha256": hashlib.sha256(payload).hexdigest()}
    manifest = {
        "assetId": asset,
        "category": category,
        "sourceUrl": source_url,
        "archiveUrl": zip_url,
        "author": "ambientCG",
        "license": "CC0-1.0",
        "licenseUrl": "https://docs.ambientcg.com/license/",
        "captureMethod": "photogrammetry",
        "commercialUse": True,
        "redistribution": True,
        "modification": True,
        "retrievedAt": datetime.now(timezone.utc).isoformat(),
        "maps": maps,
        "evidenceNotice": "Source selected from official ambientCG photo-scanned asset pages; individual license/imagery review still required."
    }
    if category == "road":
        # Two genuine photo PBRs form a distinct dirt track and green verge.
        verge = fetch("grassland", dest / "verge-pbr")
        manifest["vergeSourceUrl"] = verge["sourceUrl"]
        manifest["vergePbrDir"] = "verge-pbr"
    (dest / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--category", choices=sorted(ASSETS), required=True)
    p.add_argument("--output", required=True)
    a = p.parse_args()
    manifest = fetch(a.category, a.output)
    print("CC0_PHOTOGRAMMETRY_DOWNLOAD", manifest["assetId"], "CANDIDATE_ONLY")
