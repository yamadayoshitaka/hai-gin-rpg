import hashlib
import json
import pathlib
import re
import tempfile
import urllib.parse
import urllib.request
import zipfile

LIMIT = 200 * 1024 * 1024
AUDIO = {".ogg", ".wav", ".mp3", ".flac", ".m4a"}

def kenney_download(page_url, target):
    from playwright.sync_api import sync_playwright
    parsed = urllib.parse.urlsplit(page_url)
    if parsed.scheme != "https" or parsed.hostname not in ("kenney.nl", "www.kenney.nl") or not parsed.path.startswith("/assets/"):
        raise ValueError("Expected official Kenney asset page")
    with sync_playwright() as p:
        browser = p.chromium.launch()
        try:
            context = browser.new_context(accept_downloads=True)
            page = context.new_page()
            response = page.goto(page_url, wait_until="domcontentloaded", timeout=60000)
            if response is None or not response.ok:
                raise ValueError("Official asset page unavailable")
            actual = urllib.parse.urlsplit(page.url)
            if actual.scheme != "https" or actual.hostname not in ("kenney.nl", "www.kenney.nl"):
                raise ValueError("Unexpected page redirect")
            license_link = page.get_by_role("link", name="CC0 License", exact=True)
            href = license_link.get_attribute("href", timeout=10000)
            if not href or urllib.parse.urlsplit(href).hostname != "creativecommons.org" or "/publicdomain/zero/1.0" not in href:
                raise ValueError("CC0 license label could not be confirmed")
            page.get_by_role("link", name="Download", exact=True).click(timeout=15000)
            free = page.get_by_role("link", name="Continue without donating...", exact=True)
            with page.expect_download(timeout=90000) as pending:
                free.click(timeout=15000)
            download = pending.value
            if pathlib.Path(download.suggested_filename).suffix.lower() != ".zip":
                raise ValueError("Official download is not named as a ZIP")
            download.save_as(target)
            return download.suggested_filename
        finally:
            browser.close()

def direct_download(url, target):
    if urllib.parse.urlsplit(url).scheme != "https":
        raise ValueError("HTTPS required")
    with urllib.request.urlopen(url, timeout=60) as r:
        if urllib.parse.urlsplit(r.geturl()).scheme != "https":
            raise ValueError("Insecure redirect")
        data = r.read(LIMIT + 1)
    if len(data) > LIMIT:
        raise ValueError("Package too large")
    target.write_bytes(data)
    return pathlib.PurePosixPath(urllib.parse.urlsplit(url).path).name

def main():
    base = pathlib.Path(__file__).resolve().parents[1]
    sources = []
    for manifest in sorted((base / "manifests").glob("kenney-*-audio-members.json")):
        m = json.loads(manifest.read_text())
        sources.append({**m, "id": m["packageId"], "package": True, "downloadMethod": "kenney_free_browser"})
    out = base / "generated/audio-discovery"
    out.mkdir(parents=True, exist_ok=True)
    report = []
    seen = set()
    for item in sources:
        if not item.get("package") or not all(item.get(k) is True for k in ("licenseVerified", "commercialUse", "redistributionAllowed")):
            continue
        ident = item["id"]
        try:
            if not re.fullmatch(r"[A-Za-z0-9_-]+", ident) or ident in seen:
                raise ValueError("Invalid or duplicate ID")
            seen.add(ident)
            method = item.get("downloadMethod", "direct")
            with tempfile.TemporaryDirectory(dir=out) as tmp:
                archive = pathlib.Path(tmp) / "source.zip"
                if method == "kenney_free_browser":
                    filename = kenney_download(item["sourceUrl"], archive)
                elif method == "direct":
                    filename = direct_download(item["downloadUrl"], archive)
                else:
                    raise ValueError("Unknown download method")
                if not 0 < archive.stat().st_size <= LIMIT:
                    raise ValueError("Invalid package size")
                with zipfile.ZipFile(archive) as z:
                    files = [{"member": v.filename, "bytes": v.file_size} for v in z.infolist() if not v.is_dir() and pathlib.PurePosixPath(v.filename).suffix.lower() in AUDIO]
                    if not files:
                        raise ValueError("No audio files found")
                with archive.open("rb") as f:
                    digest = hashlib.file_digest(f, "sha256").hexdigest()
                destination = out / (ident + ".zip")
                archive.replace(destination)
            report.append({"id": ident, "sha256": digest, "archive": destination.name, "originalFilename": filename, "sourceUrl": item["sourceUrl"], "downloadMethod": method, "files": files, "status": "pending_member_mapping"})
        except Exception as e:
            report.append({"id": ident, "status": "error", "error": str(e)})
    (out / "package-inventory.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if not report or any(x["status"] == "error" for x in report):
        raise SystemExit(1)

if __name__ == "__main__":
    main()
