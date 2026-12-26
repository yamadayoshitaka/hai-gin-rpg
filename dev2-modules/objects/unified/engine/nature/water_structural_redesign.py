"""DEV2 isolated structural water topology prototype. NOT approved or placed."""
import math

def strip(name,stations,z,segments=12):
    vertices=[];faces=[]
    for j,(y,center,width) in enumerate(stations):
        for i in range(segments+1):
            u=i/segments
            vertices.append((center+(2*u-1)*width,y,z(u,j/(len(stations)-1))))
    for j in range(len(stations)-1):
        for i in range(segments):
            a=j*(segments+1)+i
            faces.append((a,a+1,a+segments+2,a+segments+1))
    return {"name":name,"vertices":vertices,"faces":faces}

def shallows():
    stations=[]
    for j in range(33):
        v=j/32
        stations.append((4*(v-.5),.16*math.sin(2.8*math.pi*v),
                         1.15*(.77+.14*math.sin(2*math.pi*v))*
                         (.42+.58*math.sin(math.pi*(.04+.92*v))**.6)))
    bed=strip("PhotoPBRRiverbed",stations,lambda u,v:-.20+.02*math.sin(11*u+7*v))
    water=strip("TransparentWater",[(y,c,w*.94) for y,c,w in stations],
                lambda u,v:-.06+.004*math.sin(8*u+13*v))
    left=strip("LeftBank",[(y,c-w*.94,w*.18) for y,c,w in stations],
               lambda u,v:-.13+.09*u)
    right=strip("RightBank",[(y,c+w*.94,w*.18) for y,c,w in stations],
                lambda u,v:-.04-.09*u)
    return {"bed":bed,"water":water,"left_bank":left,"right_bank":right,
            "water_alpha":.24,"water_ior":1.333,
            "photo_pbr_required":True}

def waterfall():
    ribbons=[]
    for k in range(7):
        stations=[]
        for j in range(36):
            v=j/35
            stations.append((v*3.1,(k-3)*.17+.06*math.sin(9*v+k),
                             .055*(1-.18*v)))
        ribbons.append(strip("SeparateRibbon_%02d"%k,stations,
                            lambda u,v:1.55-2.2*v+.05*math.sin(28*v+u*7+k),
                            segments=3))
    spray=[]
    for k in range(42):
        theta=k*2.3999632297;r=.12+.65*math.sqrt((k+.5)/42)
        x=r*math.cos(theta);y=.55*r*math.sin(theta)
        spray.append({"name":"Spray_%02d"%k,
                      "vertices":[(x-.02,y,-.64),(x+.02,y,-.64),
                                  (x+.01,y-.03,-.46),(x-.01,y-.03,-.46)],
                      "faces":[(0,1,2,3)]})
    return {"ribbons":ribbons,"spray":spray,
            "pool_required":"terrain_fitted_nonrectangular",
            "photo_pbr_required":True}

def validate():
    def check(obj):
        if isinstance(obj,dict):
            if "vertices" in obj:
                assert obj["vertices"] and obj["faces"]
                assert all(len(v)==3 and all(math.isfinite(x) for x in v)
                           for v in obj["vertices"])
                assert all(max(face)<len(obj["vertices"]) for face in obj["faces"])
            for v in obj.values():check(v)
        elif isinstance(obj,list):
            for v in obj:check(v)
    check(shallows());check(waterfall())
    return True

if __name__=="__main__":
    validate()
    print("STRUCTURAL_TOPOLOGY_OK; VISUAL_APPROVAL_REQUIRED")
