"""Merge semantic recognition and metric observations; never approve automatically."""
import math
from semantic import run as validate

def run(semantic, measurement, tolerance=0.05):
    validate(semantic)
    if not math.isfinite(tolerance) or not 0<=tolerance<=1:
        raise ValueError("invalid relative tolerance")
    if measurement.get("objectId")!=semantic["objectId"] or measurement.get("status")!="candidate":
        raise ValueError("measurement identity mismatch")
    if not measurement.get("structure_ready"):
        raise ValueError("metric measurement not ready")
    measured={}
    for row in measurement["parts"]:
        if row["id"] in measured: raise ValueError("duplicate measured part")
        measured[row["id"]]=row
    parts=[]
    conflicts=[]
    missing=list(semantic["missingInformation"])
    for part in semantic["parts"]:
        pid=part["id"]
        row=measured.get(pid)
        if row is None:
            missing.append({"field":pid,"severity":"blocking","reason":"metric part observation missing"})
            continue
        size=[row["dimensions"][k] for k in ("width","depth","height")]
        center=[row["center"][k] for k in ("x","y","z")]
        if not all(isinstance(v,(int,float)) and math.isfinite(v) and v>0 for v in size):
            raise ValueError("invalid metric size: "+pid)
        if not all(isinstance(v,(int,float)) and math.isfinite(v) for v in center):
            raise ValueError("invalid metric center: "+pid)
        estimate=part.get("estimatedSizeM")
        if estimate:
            for axis,a,b in zip("XYZ",estimate,size):
                if abs(a-b)/a>tolerance:
                    conflicts.append({"partId":pid,"axis":axis,"estimatedM":a,"measuredCandidateM":b})
        parts.append({"id":pid,"size":size,"center":center,"materialId":part["materialId"],
                      "process":part["process"],"machining":part.get("machining",{}),
                      "measurementId":pid,"provenance":row["provenance"],"source":row["source"],
                      "semanticProvenance":part["provenance"],"review_required":True})
    return {"status":"candidate","objectId":semantic["objectId"],"parts":parts,
            "assemblies":semantic["assemblies"],"conflicts":conflicts,"missingInformation":missing,
            "relativeTolerance":tolerance,"structureReady":not conflicts and not any(x["severity"]=="blocking" for x in missing),
            "review_required":True,"approvalRequired":True}
