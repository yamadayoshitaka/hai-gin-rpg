"""Deterministic synthetic cheek diagnostics tests; no Blender or CI required."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from cheek_diagnostics_v4 import diagnose

def main():
    landmarks={"left_eye_outer":[.3,.32],"right_eye_outer":[.7,.32],
               "mouth_left":[.42,.64],"mouth_right":[.58,.64]}
    with TemporaryDirectory() as temp:
        root=Path(temp)
        bright=np.full((128,128,3),180,dtype=np.uint8)
        dark=bright.copy()
        dark[48:85,25:60,:]=60
        a,b=root/"hair.png",root/"bare.png"
        Image.fromarray(dark).save(a)
        Image.fromarray(bright).save(b)
        result=diagnose(a,b,landmarks)
        assert result["cheeks"]["left"]["hair_occlusion_delta"]>0
        assert result["cheeks"]["left"]["suspected_hair_shadow"]
        same=diagnose(b,b,landmarks)
        assert all(not x["suspected_hair_shadow"] for x in same["cheeks"].values())
    print("cheek diagnostic contracts PASS")

if __name__=="__main__":main()
