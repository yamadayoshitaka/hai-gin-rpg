"""Encode mobile terrain maps using KTX-Software toktx (4.x)."""
import argparse
import subprocess
import tempfile
from pathlib import Path
from PIL import Image

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--source", type=Path, default=Path("generated/terrain-pbr/1024"))
    p.add_argument("--output", type=Path, default=Path("generated/terrain-ktx2"))
    p.add_argument("--toktx", default="toktx")
    a = p.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        for material in ("grass","soil","wasteland","gravel","rock","stone","brick","moss","sand","char"):
            for kind in ("basecolor","normal","orm"):
                src = a.source / material / (kind + ".png")
                dst = a.output / material / (kind + ".ktx2")
                dst.parent.mkdir(parents=True, exist_ok=True)
                with Image.open(src) as im:
                    im = im.convert("RGB")
                    assert im.size == (1024,1024), src
                    if kind == "orm":
                        im = im.resize((512,512), Image.Resampling.BOX)
                    prepared = Path(tmp) / "input.png"
                    im.save(prepared)
                args = [a.toktx, "--t2", "--genmipmap", "--assign_oetf", "srgb" if kind == "basecolor" else "linear"]
                if kind == "normal":
                    args += ["--encode", "uastc", "--uastc_quality", "2", "--zcmp", "3", "--normal_mode"]
                else:
                    args += ["--encode", "etc1s", "--qlevel", "180"]
                subprocess.run(args + [str(dst), str(prepared)], check=True)
                with dst.open("rb") as f:
                    assert f.read(12) == bytes.fromhex("ab4b5458203230bb0d0a1a0a"), dst
                print(dst, dst.stat().st_size)
if __name__ == "__main__":
    main()
