"""Synthetic UV bake contracts, independent of Blender and CI."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from PIL import Image
from photo_uv_bake_v4 import bake

def main():
    with TemporaryDirectory() as temp:
        root=Path(temp)
        source=np.zeros((32,32,3),dtype=np.uint8);source[:]=[210,85,45]
        base=np.zeros((256,256,3),dtype=np.uint8);base[:]=[120,120,120]
        photo=root/"photo.png";atlas=root/"atlas.png"
        Image.fromarray(source).save(photo);Image.fromarray(base).save(atlas)
        pts=[[0,0,.2,.8],[1,0,.8,.8],[0,1,.2,.2]]
        report=bake(photo,atlas,pts,[[0,1,2]],root/"out",256)
        assert 0<report["coverage_fraction"]<1,report
        result=np.asarray(Image.open(root/"out"/"skin_albedo.png"))
        assert (result[60,60]==[210,85,45]).all(),result[60,60]
        assert (result[250,250]==[120,120,120]).all(),result[250,250]
        assert (root/"out"/"skin_photo_coverage.png").exists()
        try:bake(photo,atlas,[[0,0,.2,.8],[1,0,.8,.8],[0,1,float('nan'),.2]],[[0,1,2]],root/"bad",256)
        except ValueError:pass
        else:raise AssertionError("Nonfinite correspondence must fail")
        try:bake(photo,atlas,pts,[[0,1,7]],root/"bad",256)
        except ValueError:pass
        else:raise AssertionError("Invalid triangle must fail")
        for invalid in ([[0,1,2.5]], [["0","1","2"]]):
            try:bake(photo,atlas,pts,invalid,root/"bad",256)
            except ValueError:pass
            else:raise AssertionError("Noninteger triangle indices accepted")
    print("photo UV bake regression PASS")

if __name__=="__main__":main()
