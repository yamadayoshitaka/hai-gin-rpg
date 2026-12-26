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
        stations.append((4*(v-.5),.30*math.sin(1.8*math.pi*v)+.045*math.sin(13*v),
                         1.15*(.82+.17*math.sin(2*math.pi*v))*
                         (.78+.22*math.sin(math.pi*(.04+.92*v))**.6)))
    bed=strip("PhotoPBRRiverbed",stations,lambda u,v:-.20+.035*math.sin(11*u+7*v)+.025*math.cos(19*u-8*v))
    water=strip("TransparentWater",[(y,c,w*.94) for y,c,w in stations],
                lambda u,v:-.06+.004*math.sin(8*u+13*v))
    left=strip("LeftBank",[(y,c-w*1.25,w*.46) for y,c,w in stations],
               lambda u,v:-.08+.25*(1-u)+.04*math.sin(v*23+u*5))
    right=strip("RightBank",[(y,c+w*1.25,w*.46) for y,c,w in stations],
                lambda u,v:-.08+.25*u+.04*math.sin(v*19+u*7))
    return {"bed":bed,"water":water,"left_bank":left,"right_bank":right,
            "water_alpha":.24,"water_ior":1.333,
            "photo_pbr_required":True}

def waterfall():
    ribbons=[]
    for k in range(7):
        stations=[]
        for j in range(36):
            v=j/35
            stations.append((.16*v+.045*math.sin(5*v+k),(k-3)*.14+.07*math.sin(9*v+k),
                             .16*(1-.12*v)*(0.83+.17*math.sin(k*1.4+v*12))))
        ribbons.append(strip("SeparateRibbon_%02d"%k,stations,
                            lambda u,v:1.55-2.2*v+.05*math.sin(28*v+u*7+k),
                            segments=7))
    # Low, irregular foam patches around the plunge point instead of tall needles.
    spray=[]
    for k in range(42):
        theta=k*2.3999632297
        radius=.10+.65*math.sqrt((k+.5)/42)
        x=radius*math.cos(theta)
        y=.55*radius*math.sin(theta)
        size=.045+.055*(1-radius)
        height=-.633+.014*math.sin(k*1.8)
        verts=[]
        for i in range(8):
            a=math.tau*i/8
            radial=size*(.76+.24*math.sin(k*1.31+i*2.2))
            verts.append((x+radial*math.cos(a),y+radial*.65*math.sin(a),height))
        spray.append({"name":"FoamPatch_%02d"%k,
                      "vertices":verts,"faces":[tuple(range(8))]})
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
