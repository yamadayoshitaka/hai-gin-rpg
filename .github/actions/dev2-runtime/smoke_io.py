import hashlib
import os
import tempfile
from pathlib import Path

root = Path("work/runtime")
root.mkdir(parents=True, exist_ok=True)
with tempfile.TemporaryDirectory(dir=root) as tmp:
    source = Path(tmp) / "pending"
    target = Path(tmp) / "result"
    payload = b"abc"
    with source.open("wb") as f:
        f.write(payload)
        f.flush()
        os.fsync(f.fileno())
    os.replace(source, target)
    assert not source.exists()
    assert target.read_bytes() == payload
    assert hashlib.sha256(target.read_bytes()).hexdigest() == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
assert not Path(tmp).exists()
print("DEV2_SMOKE_IO_OK")
