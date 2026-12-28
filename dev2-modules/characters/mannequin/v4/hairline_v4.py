"""Visible forehead boundary fitting, separate from bald facial accuracy.

Only conservative hair/skin transition evidence is measured. A single image
cannot reveal hidden hair roots, distinguish every fringe, or establish a
person's true anatomical hairline. Unknown evidence is never a numeric score.
"""
import json
import subprocess
import numpy as np
from PIL import Image
from scipy.ndimage import map_coordinates, gaussian_filter1d

HAIRLINE = ("hairline_height", "hairline_temple_L", "hairline_temple_R")
COLUMNS = np.linspace(-.60, .60, 13)
ROWS = np.linspace(-.28, -1.15, 88)
GROUPS = {"center": range(4, 9), "image_left": range(0, 4), "image_right": range(9, 13)}
# The L/R controls are anatomical, not image-space (front-facing viewer).
AXIS_REGION = dict(zip(HAIRLINE, ("center", "image_right", "image_left")))


def _lab(rgb):
    """sRGB to CIE Lab (D65), preserving relative skin/hair separation."""
    x = np.asarray(rgb, dtype=float) / 255.
    x = np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055)**2.4)
    xyz = x @ np.array([[.4124564, .2126729, .0193339],
                        [.3575761, .7151522, .1191920],
                        [.1804375, .072175, .9503041]])
    xyz /= np.array([.95047, 1., 1.08883])
    f = np.where(xyz > .008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack((116*f[..., 1]-16, 500*(f[..., 0]-f[..., 1]),
                     200*(f[..., 1]-f[..., 2])), axis=-1)


def _frame(pts):
    a, b = (np.asarray(pts[f"left_eye_{k}"], float) for k in ("inner", "outer"))
    c, d = (np.asarray(pts[f"right_eye_{k}"], float) for k in ("inner", "outer"))
    l, r = (a+b)/2, (c+d)/2
    u = r-l
    ipd = float(np.linalg.norm(u))
    if ipd < 24 or not np.isfinite(ipd):
        raise ValueError("Face too small for visible hairline evidence")
    x = u/ipd
    y = np.array([-x[1], x[0]])
    return (l+r)/2, x, y, ipd


def _sample(rgb, frame, xs, ys):
    origin, x, y, ipd = frame
    xs, ys = np.broadcast_arrays(np.asarray(xs), np.asarray(ys))
    p = origin + ipd * (xs[..., None]*x + ys[..., None]*y)
    flat = p.reshape(-1, 2)
    h,w = rgb.shape[:2]
    if (flat[:,0] < 0).any() or (flat[:,0] > w-1).any() or (flat[:,1] < 0).any() or (flat[:,1] > h-1).any():
        raise ValueError("Forehead scan outside image")
    ans = np.column_stack([map_coordinates(rgb[..., i].astype(float),
                           [flat[:,1], flat[:,0]], order=1, prefilter=False)
                           for i in range(3)])
    return ans.reshape(p.shape[:-1]+(3,))


def observe(path, points=None):
    """Return measured (visible boundary only) or unobservable with reasons.

    Uses face-landmark coordinates in native pixels; scans fixed IPD-normalized
    forehead strips; checks skin consistency, boundary contrast, continuity,
    bilateral coverage and symmetry. No learned occlusion confidence is
    fabricated. Some otherwise valid photographs are intentionally rejected.
    """
    if points is None:
        from front_metric_v4 import read_front
        try:
            points = read_front(path)
        except (ValueError, RuntimeError, OSError) as e:
            return {"state": "unobservable", "reason": str(e), "boundary": []}
    with Image.open(path) as im:
        rgb = np.asarray(im.convert("RGB"))
    try:
        frame = _frame(points)
        # Cheek skin samples: patch medians, avoid eye makeup and lips.
        xx, yy = np.meshgrid(np.r_[np.linspace(-.62,-.38,9),np.linspace(.38,.62,9)],
                             np.linspace(.34,.56,7))
        cheek = _lab(_sample(rgb, frame, xx, yy))
        cheek = cheek.reshape(-1,3)
        # Robust chromatic center with luminance tolerated separately.
        skin = np.median(cheek, axis=0)
        scale = np.array([.35, 1., 1.])
        spread = np.linalg.norm((cheek-skin)*scale,axis=1)
        # Extremely variable cheek palettes usually mean makeup/occlusion;
        # no inference on such input.
        if np.quantile(spread,.8) > 13.:
            raise ValueError("Skin reference too variable (occlusion or lighting)")
        tol = float(np.clip(3*np.median(spread)+5, 9, 17))
        corners = _lab(np.array([rgb[0,0],rgb[0,-1],rgb[-1,0],rgb[-1,-1]]))
        # Use only consistent corner colors to identify obvious background edges.
        bg = []
        for i in range(len(corners)):
            if sum(np.linalg.norm(corners[i]-corners[j]) < 10 for j in range(len(corners))) >= 2:
                bg.append(corners[i])
        boundary=[]
        rejected=[]
        for i,x in enumerate(COLUMNS):
            dy,dx=np.meshgrid(ROWS, x+np.linspace(-.018,.018,5), indexing="ij")
            rgb_strip=_sample(rgb,frame,dx,dy)
            lab=np.median(_lab(rgb_strip),axis=1)
            distance=gaussian_filter1d(np.linalg.norm((lab-skin)*scale,axis=1),1.)
            # A visible continuous forehead is necessary; hair at eyebrow
            # level/very low is considered possible fringe, not hairline.
            if np.mean(distance[:9] < tol) < .85:
                boundary.append(None);rejected.append(f"column {i}: forehead obscured");continue
            # First sustained nonskin segment after skin. A few short holes
            # are tolerated, but large texture interruption is treated as occlusion.
            found=None
            for j in range(12,len(ROWS)-10):
                if np.mean(distance[j:j+10] > tol+3) < .85:continue
                if np.mean(distance[:j] < tol) < .80:continue
                if abs(ROWS[j]) < .51:
                    break
                before=np.median(lab[max(0,j-7):j-2],axis=0)
                after=np.median(lab[j+3:j+8],axis=0)
                if np.linalg.norm((before-after)*scale) < 9:continue
                if bg and min(np.linalg.norm(after-a) for a in bg) < 9:
                    break  # background/scalp silhouette is not a hair root
                found=float(ROWS[j])
                break
            boundary.append(found)
            if found is None:rejected.append(f"column {i}: no clear skin-hair transition")
        valid=[(i,v) for i,v in enumerate(boundary) if v is not None]
        # No partial inference: all regions must have evidence.
        counts={g:sum(boundary[i] is not None for i in ids) for g,ids in GROUPS.items()}
        reasons=[]
        if len(valid)<11 or any(counts[g]<len(ids)-1 for g,ids in GROUPS.items()):
            reasons.append("Insufficient bilateral visible forehead; possible fringe/occlusion")
        if valid:
            if any(abs(a-b) > .17*max(1,j-i) for (i,a),(j,b) in zip(valid,valid[1:])):
                reasons.append("Irregular or diagonal transitions; possible fringe")
            left=[boundary[i] for i in GROUPS["image_left"] if boundary[i] is not None]
            right=[boundary[i] for i in GROUPS["image_right"] if boundary[i] is not None]
            if left and right and abs(np.median(left)-np.median(right)) > .18:
                reasons.append("Asymmetric boundary; true hairline cannot be inferred")
        result={"state":"unobservable" if reasons else "visible_boundary_measured",
                "reason":"; ".join(reasons) if reasons else "Visible transition only; hair roots and anatomical hairline not verified",
                "boundary":[{"x_ipd":float(x),"y_ipd":v} for x,v in zip(COLUMNS,boundary)],
                "visible_columns":len(valid), "columns_total":len(COLUMNS),
                "region_valid_columns":counts, "rejected_columns":rejected,
                "anatomical_hairline_verified":False}
        return result
    except ValueError as e:
        return {"state":"unobservable","reason":str(e),"boundary":[],"anatomical_hairline_verified":False}


def compare(reference, rendered):
    """Independent visible boundary disagreement in IPD units, not 95% score."""
    if any(x.get("state")!="visible_boundary_measured" for x in (reference,rendered)):
        return {"state":"unobservable","error_ipd":None,"reason":"Reference or render visible hairline unavailable"}
    a,b=[{round(p["x_ipd"],6):p["y_ipd"] for p in x["boundary"]} for x in (reference,rendered)]
    diffs=[None if a.get(round(x,6)) is None or b.get(round(x,6)) is None
           else abs(a[round(x,6)]-b[round(x,6)]) for x in COLUMNS]
    errs={g:[diffs[i] for i in ids if diffs[i] is not None] for g,ids in GROUPS.items()}
    if any(len(errs[g])<len(ids)-1 for g,ids in GROUPS.items()) or sum(x is not None for x in diffs)<10:
        return {"state":"unobservable","error_ipd":None,"reason":"Insufficient corresponding visible regions"}
    rg={k:float(np.mean(v)) for k,v in errs.items()}
    return {"state":"measured_visible_boundary","error_ipd":max(rg.values()),
            "regional_error_ipd":rg,"worst_point_error_ipd":float(max(v for v in diffs if v is not None)),
            "anatomical_hairline_verified":False}


def candidate_proposals(values, defs, step, seen=None, metric=None):
    """Independent existing morph controls only; signed bounds, no user JSON.

    Caller consumes these proposals from its remaining total trial budget,
    renders hair-on candidates, independently audits/re-scores bald geometry,
    and keeps only improved visible hair/skin boundary with face gate preserved.
    """
    seen=set() if seen is None else seen
    if not 0 < step <= 1:raise ValueError("step must be 0..1")
    if not all(axis in defs and defs[axis].get("type")=="morph" for axis in HAIRLINE):
        return []
    axes=sorted(HAIRLINE,key=lambda a:-(metric or {}).get("regional_error_ipd",{}).get(AXIS_REGION[a],0.))
    out=[]
    for axis in axes:
        definition=defs[axis];current=float(values.get(axis,definition["default"]))
        for sign in (-1,1):
            v=round(float(np.clip(current+sign*step,definition["min"],definition["max"])),6)
            if v==current:continue
            p=dict(values);p[axis]=v;f=json.dumps(p,sort_keys=True,separators=(",",":"))
            if f in seen:continue
            seen.add(f);out.append((axis,p))
    return out


def bounded_fit(reference, initial, defs, evaluate, budget, step=.25, seen=None):
    """Fit observable boundary with real evaluator callback under caller budget.

    initial/evaluate return: {"values": ..., "hairline": observe(...),
       "face_metric": compare_front(...), ...} and evaluator may raise on failure.
    The stage never accepts a lower bald score, worsened point error or loss of
    target_met. Candidate results are retained by the caller only after final
    verification; this function merely picks the candidate and reports trials.
    Caller includes every attempted candidate in the same global limit.
    """
    if not isinstance(budget,int) or not 0<=budget<=100:
        raise ValueError("Budget must be remaining candidate slots 0..100")
    if not 0<step<=1:raise ValueError("step must be 0..1")
    seen=set() if seen is None else seen
    best=initial
    bm=compare(reference,initial["hairline"])
    attempts=[]
    if bm["state"]!="measured_visible_boundary":
        return best,{"state":"unobservable","reason":bm["reason"],"attempts":[],"candidates_used":0}
    initial_face=initial["face_metric"]
    if not all(k in initial_face for k in ("score","worst_point_error","target_met")):
        raise ValueError("Hairline fitting requires independent bald face metric")
    while len(attempts)<budget and step>=.02:
        improved=False
        proposals=candidate_proposals(best["values"],defs,step,set(seen),bm)
        for axis,values in proposals:
            if len(attempts)>=budget:break
            record={"axis":axis,"requested_values":values}
            seen.add(json.dumps(values,sort_keys=True,separators=(",",":")))
            attempts.append(record)
            try:
                c=evaluate(values)
                metric=compare(reference,c["hairline"])
                face=c["face_metric"]; bf=best["face_metric"]
                record["metric"]=metric
                record["face_score"]=float(face["score"])
                safe=(face["score"]>=bf["score"]-1e-8 and
                      face["worst_point_error"]<=bf["worst_point_error"]+1e-8 and
                      (not bf["target_met"] or face["target_met"]))
                if not safe:
                    record["state"]="bald_face_regression_rejected";continue
                if metric["state"]!="measured_visible_boundary":
                    record["state"]="unobservable_rejected";continue
                if metric["error_ipd"]<bm["error_ipd"]-1e-5:
                    best,bm=c,metric
                    record["state"]="improved";improved=True
                else:record["state"]="no_improvement"
            except (ValueError,RuntimeError,OSError,subprocess.SubprocessError) as e:
                record["state"]="failed";record["error"]=str(e)
            # Later proposals in this group are relative to the previous best;
            # restart coordinate search when an improvement is found.
            if improved:break
        if not improved:step*=.5
        if not proposals and step<.02:break
    return best,{"state":"visible_boundary_only_review","metric":bm,"attempts":attempts,
                 "candidates_used":len(attempts),"anatomical_hairline_verified":False}
