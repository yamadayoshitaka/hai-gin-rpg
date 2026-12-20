"""New recovery animation pose definitions; no legacy asset mutation.
Angles are degrees, in anatomical semantic axes, not rig-local axes.
Rig adapter and contact validation are required before export.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class Pose:
    time: float
    trunk: float
    hip: float
    knee: float
    elbow: float

def fall(direction):
    return {"direction": direction, "poses": [
        Pose(0, 0, 5, 10, 25),
        Pose(.12, 15, 25, 40, 65),
        Pose(.32, 55, 45, 65, 90),
        Pose(.55, 85, 15, 25, 45),
        Pose(.75, 90, 5, 10, 25)]}

MOTIONS = {"down_"+d: fall(d) for d in ("front","back","left","right")}

def validate():
    for motion in MOTIONS.values():
        poses = motion["poses"]
        assert all(a.time < b.time for a,b in zip(poses,poses[1:]))
        for p in poses:
            assert 0 <= p.knee <= 140
            assert 0 <= p.elbow <= 150
            assert 0 <= p.hip <= 120

if __name__ == "__main__":
    validate()
