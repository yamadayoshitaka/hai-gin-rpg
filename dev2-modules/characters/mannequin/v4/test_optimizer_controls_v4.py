"""Optimizer parameter contracts; no Blender or network required."""
import copy
from optimize_reference_100 import mutate, CONTROLS

def main():
    cfg={"shape":{"nose-width1":-.1},
         "brows":{"L":{"peak":.63,"height":-.0095,"arch":.003,"width":.042}},
         "hair":{"flow":{"part":.58,"strand_radius":.00039,"volume":1.12},
                 "sections":{"bang_left":{"width":1.4}}},
         "face_structure":{"eye_L":{"upper_open":.88}}}
    cases=[("shape","nose-width1",.04),
           ("brows","L","peak",.025),
           ("brows","L","height",.0005),
           ("hair","flow","part",.035),
           ("hair","sections","bang_left","width",.05),
           ("face_structure","eye_L","upper_open",.06)]
    for control in cases:
        a=copy.deepcopy(cfg)
        assert mutate(a,control,1),control
        assert a!=cfg,control
    assert mutate(copy.deepcopy(cfg),("hair","sections","missing","width",.05),1) is False
    peak=copy.deepcopy(cfg)
    peak["brows"]["L"]["peak"]=.75
    assert mutate(peak,("brows","L","peak",.025),1) is False
    assert len(CONTROLS)>20
    print("optimizer control regression PASS")

if __name__=="__main__":main()
