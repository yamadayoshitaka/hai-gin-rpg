"""Synthetic paired-render hair occupancy regression; no Blender/CI required."""
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from hair_diagnostics_v4 import analyze,save_difference_mask

def main():
    landmarks={"left_eye_outer":[.32,.38],"right_eye_outer":[.68,.38],"chin":[.50,.78]}
    with TemporaryDirectory() as tmp:
        p=Path(tmp)
        bare=np.full((128,128,3),190,dtype=np.uint8)
        hair=bare.copy()
        hair[19:47,40:87]=35
        on,off=p/"hair.png",p/"bare.png"
        Image.fromarray(hair).save(on)
        Image.fromarray(bare).save(off)
        result=analyze(on,off,landmarks)
        assert result["hair_pixel_count"]>0,result
        assert result["hair_bounds_pixels"] is not None,result
        assert result["hair_occupancy_fraction"]>0,result
        count=save_difference_mask(on,off,landmarks,p/"mask.png")
        mask=np.asarray(Image.open(p/"mask.png"))
        assert count==result["hair_pixel_count"]
        assert np.count_nonzero(mask)==count
        empty=analyze(off,off,landmarks)
        assert empty["hair_pixel_count"]==0,empty
        assert empty["hair_bounds_pixels"] is None,empty
    print("hair occupancy regression PASS")

if __name__=="__main__":main()
