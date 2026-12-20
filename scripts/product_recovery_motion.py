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


# Semantic poses: rig-specific axes and contact solving are separate.
def sequence(direction, rows):
    return {"direction": direction, "poses": [Pose(*row) for row in rows]}

for name, direction, rows in [
    ("down_heavy", "back", [(0,0,5,10,25),(.18,35,30,50,70),(.5,90,20,35,45)]),
    ("down_spin", "left", [(0,0,5,10,25),(.2,45,35,55,80),(.65,90,15,25,45)]),
    ("knockup_vertical", "up", [(0,0,5,10,25),(.2,10,35,65,75),(.5,20,25,45,50)]),
    ("knockup_diagonal", "diagonal", [(0,0,5,10,25),(.2,35,40,70,80),(.5,55,25,45,50)]),
    ("recover_ready", "front", [(0,20,30,45,70),(.4,0,10,15,45)]),
    ("recover_guard", "front", [(0,25,35,55,90),(.5,5,15,25,90)]),
]:
    MOTIONS[name] = sequence(direction, rows)

for direction in ("back","front","left","right"):
    MOTIONS["idle_down_"+direction] = sequence(direction, [(0,90,15,25,45),(1,90,15,25,45)])
    MOTIONS["getup_"+direction] = sequence(direction, [
        (0,90,15,25,45),(.25,75,50,80,90),(.6,45,85,115,65),
        (1.0,25,55,80,45),(1.4,5,10,15,30)])

def validate():
    assert len(MOTIONS) == 18
    for motion in MOTIONS.values():
        poses = motion["poses"]
        assert all(a.time < b.time for a,b in zip(poses,poses[1:]))
        for p in poses:
            assert 0 <= p.knee <= 140
            assert 0 <= p.elbow <= 150
            assert 0 <= p.hip <= 120

if __name__ == "__main__":
    validate()
