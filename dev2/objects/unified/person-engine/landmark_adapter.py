"""Convert externally detected normalized landmarks into metric observations.
Requires calibrated orthographic front and side views; never assumes image depth.
"""
import math

def observations(front, side, bindings, front_frame, side_frame, tolerance=.015):
    # frame = (pixel width, pixel height, metres per pixel, origin x px, origin y px)
    def convert(point, frame):
        w,h,s,ox,oy = frame
        if not all(map(math.isfinite, frame)) or min(w,h,s)<=0:
            raise ValueError("invalid calibration")
        x,y,c = point
        if not all(map(math.isfinite, point)) or not all(0<=v<=1 for v in point):
            raise ValueError("invalid normalized landmark")
        return (x*w-ox)*s, (oy-y*h)*s, c
    if not math.isfinite(tolerance) or tolerance <= 0:
        raise ValueError("invalid tolerance")
    result = {}
    for region, pairs in bindings.items():
        result[region] = []
        for landmark, vertex in pairs:
            if landmark not in front or landmark not in side:
                continue
            x,z1,c1 = convert(front[landmark],front_frame)
            y,z2,c2 = convert(side[landmark],side_frame)
            if abs(z1-z2)>tolerance:
                continue
            confidence = min(c1,c2)
            if confidence <= 0:
                continue
            result[region].append({"vertexId":vertex,"targetM":[x,y,(z1+z2)/2],"confidence":confidence})
    return result

if __name__ == "__main__":
    frame = (100,100,.001,50,50)
    out = observations({0:(.6,.4,1)},{0:(.7,.4,.8)},{"nose":[(0,3)]},frame,frame)
    assert out["nose"][0]["targetM"] == [.01,.02,.01]
    assert out["nose"][0]["confidence"] == .8
    print("calibration adapter passed")
