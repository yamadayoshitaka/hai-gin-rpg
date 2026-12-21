"""Local PART physics estimates. Bounding boxes are not measured solid volumes."""
import math
def positive(v):
    if type(v) not in (int,float) or not math.isfinite(v) or v<=0:
        raise ValueError("positive finite value required")
    return v
def run(structure,materials):
    if structure["status"]!="candidate" or materials["status"]!="candidate" or structure["objectId"]!=materials["objectId"]:
        raise ValueError("matching candidates required")
    master={m["id"]:m for m in materials["materials"]}
    result=[]
    for p in structure["parts"]:
        x,y,z=map(positive,p["size"])
        mat=master[p["materialId"]]["physical"]
        density=positive(mat["density"])
        volume=x*y*z
        mass=volume*density
        inertia=[mass*(y*y+z*z)/12,mass*(x*x+z*z)/12,mass*(x*x+y*y)/12]
        for v in [volume,mass,*inertia]: positive(v)
        result.append({"partId":p["id"],"materialId":p["materialId"],"sizeM":[x,y,z],
            "volumeM3":volume,"densityKgM3":density,"massKg":mass,"centerM":[0,0,0],
            "inertiaKgM2":[[inertia[0],0,0],[0,inertia[1],0],[0,0,inertia[2]]],
            "method":"uniform_solid_bounding_box_estimate","densityStatus":mat.get("valuesStatus","unknown"),
            "geometryStatus":"estimated","review_required":True})
    return {"status":"candidate","objectId":structure["objectId"],"coordinate":"PART local Z-up",
            "parts":result,"gravityMps2":9.80665,"review_required":True}
