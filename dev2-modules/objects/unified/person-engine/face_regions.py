"""Apply calibrated observations to explicitly bound anatomical regions."""
from face_fit import fit_region
REGIONS = {"eyelids", "eyebrows", "nose", "lips", "ears", "head"}

def fit_regions(vertices, bindings, observations):
    original = [tuple(v) for v in vertices]
    output = original.copy()
    used = set()
    if set(observations) - set(bindings):
        raise ValueError("unbound observation region")
    for region, ids in bindings.items():
        if region not in REGIONS:
            raise ValueError("unsupported region")
        ids = list(ids)
        if any(type(i) is not int or not 0 <= i < len(original) for i in ids):
            raise ValueError("invalid region vertex")
        if len(set(ids)) != len(ids) or used.intersection(ids):
            raise ValueError("overlapping region bindings")
        used.update(ids)
        local = {v:i for i,v in enumerate(ids)}
        anchors = []
        for obs in observations.get(region, []):
            if obs["vertexId"] not in local:
                raise ValueError("landmark outside region")
            anchors.append((local[obs["vertexId"]], obs["targetM"], obs["confidence"]))
        fitted = fit_region([original[i] for i in ids], anchors)
        for i, v in zip(ids, fitted):
            output[i] = v
    return output

if __name__ == "__main__":
    p = [(0,0,0),(.005,0,0),(.006,0,0)]
    q = fit_regions(p, {"nose":[0,1],"lips":[2]}, {"nose":[{"vertexId":0,"targetM":[0,0,.01],"confidence":1}]})
    assert q[0][2] > q[1][2] > 0
    assert q[2] == p[2]
    print("region isolation passed")
