"""Reference fitting core; coordinates must already share a metric frame.
No landmark detector or mesh mutation is implied by this module.
"""
import math

def fit_region(vertices, observations, radius=0.025, max_shift=0.012):
    """Blend measured landmark displacements into nearby anatomical vertices.
    observations: (vertex_index, target_xyz, confidence), confidence in [0,1].
    """
    if not (math.isfinite(radius) and math.isfinite(max_shift) and radius > 0 and max_shift > 0):
        raise ValueError("invalid fitting limits")
    points = [tuple(map(float, v)) for v in vertices]
    if any(len(v) != 3 or not all(map(math.isfinite, v)) for v in points):
        raise ValueError("invalid vertex")
    anchors = []
    seen = set()
    for i, target, confidence in observations:
        if type(i) is not int or not 0 <= i < len(points) or i in seen:
            raise ValueError("invalid or duplicate landmark binding")
        seen.add(i)
        target = tuple(map(float, target))
        if len(target) != 3 or not all(map(math.isfinite, target)) or not 0 <= confidence <= 1:
            raise ValueError("invalid observation")
        delta = tuple(b-a for a,b in zip(points[i], target))
        length = math.sqrt(sum(x*x for x in delta))
        scale = min(1.0, max_shift/length) if length else 1.0
        anchors.append((points[i], tuple(x*scale for x in delta), confidence))
    result = []
    for v in points:
        shift = [0.0]*3
        total = 0.0
        for origin, delta, confidence in anchors:
            d = math.dist(v, origin)
            if d >= radius:
                continue
            w = confidence*(1-d/radius)**2
            total += w
            for axis in range(3):
                shift[axis] += w*delta[axis]
        result.append(tuple(v[k]+shift[k]/max(1.0,total) for k in range(3)))
    return result

def _self_test():
    p = [(0,0,0),(.01,0,0),(.1,0,0)]
    q = fit_region(p, [(0,(0,0,.1),1)])
    assert abs(q[0][2]-.012) < 1e-9
    assert 0 < q[1][2] < q[0][2]
    assert q[2] == p[2]
    assert fit_region(p, [(0,(0,0,.1),0)]) == p
    try:
        fit_region(p, [(9,(0,0,0),1)])
    except ValueError:
        pass
    else:
        raise AssertionError("invalid binding accepted")

if __name__ == "__main__":
    _self_test()
    print("face fitting core self-test passed")
