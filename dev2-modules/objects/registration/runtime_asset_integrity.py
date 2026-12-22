"""Verify a separately approved GLB exists and matches the explicitly reviewed digest."""
import hashlib
import re
from pathlib import Path

def verify(root, relative_path, expected_sha256):
    if not isinstance(relative_path,str) or not re.fullmatch(r"generated/[A-Za-z0-9_/-]+\.glb",relative_path) or ".." in relative_path:
        raise ValueError("invalid runtime GLB path")
    if not isinstance(expected_sha256,str) or not re.fullmatch(r"[0-9a-f]{64}",expected_sha256):
        raise ValueError("explicit SHA256 digest required")
    base=Path(root).resolve(strict=True)
    target=(base/relative_path).resolve(strict=True)
    if not target.is_relative_to(base) or not target.is_file():
        raise ValueError("runtime GLB outside asset root")
    digest=hashlib.sha256()
    with target.open("rb") as file:
        for block in iter(lambda:file.read(1024*1024),b""):
            digest.update(block)
    if digest.hexdigest()!=expected_sha256:
        raise ValueError("runtime GLB SHA256 mismatch")
    if target.stat().st_size==0:
        raise ValueError("empty runtime GLB")
    return {"path":relative_path,"sha256":digest.hexdigest(),"bytes":target.stat().st_size}
