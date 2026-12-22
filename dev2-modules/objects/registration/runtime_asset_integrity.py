"""Verify a separately approved GLB exists and matches the explicitly reviewed digest."""
import hashlib
import re
import struct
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
    size=target.stat().st_size
    if size<20: raise ValueError("GLB header missing")
    with target.open("rb") as file:
        magic,version,declared_length=struct.unpack("<4sII",file.read(12))
        if magic!=b"glTF" or version!=2 or declared_length!=size:
            raise ValueError("invalid GLB v2 header or declared length")
        chunk_length,chunk_type=struct.unpack("<I4s",file.read(8))
        if chunk_type!=b"JSON" or chunk_length%4 or chunk_length<4 or chunk_length>size-20:
            raise ValueError("invalid GLB JSON chunk header")
    digest=hashlib.sha256()
    with target.open("rb") as file:
        for block in iter(lambda:file.read(1024*1024),b""):
            digest.update(block)
    if digest.hexdigest()!=expected_sha256:
        raise ValueError("runtime GLB SHA256 mismatch")
    return {"path":relative_path,"sha256":digest.hexdigest(),"bytes":target.stat().st_size}
