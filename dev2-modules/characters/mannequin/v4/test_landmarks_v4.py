"""Pure-numpy landmark geometry contract tests; no CI or Blender required."""
import numpy as np
from landmarks_v4 import POINTS, compare, LandmarkFailure

def main():
    pts = {k: [0.3 + (i % 7)*0.045, 0.25 + (i // 7)*0.055]
           for i, k in enumerate(POINTS)}
    # Stable, nondegenerate eye anchors and realistic interocular span.
    pts.update(left_eye_inner=[.43,.38], left_eye_outer=[.31,.38],
               right_eye_inner=[.57,.38], right_eye_outer=[.69,.38])
    result = compare(pts, pts)
    assert result["landmark_mean"] < 1e-9, result
    moved = {k: [v[0]*1.2+.05, v[1]*1.2-.03] for k,v in pts.items()}
    aligned = compare(pts, moved)
    assert aligned["landmark_mean"] < 1e-8, aligned
    distorted = dict(moved)
    distorted["nose_tip"] = [moved["nose_tip"][0]+.03, moved["nose_tip"][1]]
    assert compare(pts, distorted)["groups"]["nose"] > aligned["groups"]["nose"]
    bad = dict(pts)
    for k in ("left_eye_inner","left_eye_outer","right_eye_inner","right_eye_outer"):
        bad[k] = [.5,.5]
    try:
        compare(pts,bad)
    except LandmarkFailure:
        pass
    else:
        raise AssertionError("Degenerate anchors must fail")
    print("landmark geometry contracts PASS")

if __name__ == "__main__":
    main()
