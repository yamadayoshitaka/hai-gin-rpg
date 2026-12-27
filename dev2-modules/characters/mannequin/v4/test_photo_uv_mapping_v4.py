"""Synthetic landmark-to-calibrated-UV mapping contracts."""
from photo_uv_mapping_v4 import build

def main():
    points={"nose_tip":[.5,.45],"mouth_left":[.4,.7],"mouth_right":[.6,.7]}
    uv={"nose_tip":[.5,.7],"mouth_left":[.35,.4],"mouth_right":[.65,.4]}
    result=build(points,uv,[["nose_tip","mouth_left","mouth_right"]])
    assert len(result["correspondences"])==3
    assert result["triangles"]==[[0,1,2]]
    assert result["approved"] is False
    for bad in ([["nose_tip","nose_tip","mouth_right"]],
                [["nose_tip","mouth_left","missing"]]):
        try:build(points,uv,bad)
        except ValueError:pass
        else:raise AssertionError("Invalid anchor triangle accepted")
    try:build(points,{**uv,"nose_tip":[float("nan"),.7]},
              [["nose_tip","mouth_left","mouth_right"]])
    except ValueError:pass
    else:raise AssertionError("Nonfinite UV accepted")
    mirrored={**uv,"nose_tip":[.5,.1]}
    try:build(points,mirrored,[["nose_tip","mouth_left","mouth_right"]])
    except ValueError:pass
    else:raise AssertionError("Mirrored correspondence accepted")
    for bad_uv,bad_tri in (([],[["nose_tip","mouth_left","mouth_right"]]),
                           (uv,[["nose_tip","mouth_left","mouth_right"],["mouth_right","nose_tip","mouth_left"]])):
        try:build(points,bad_uv,bad_tri)
        except ValueError:pass
        else:raise AssertionError("Malformed or duplicate UV mapping accepted")
    print("photo UV mapping regression PASS")

if __name__=="__main__":main()
