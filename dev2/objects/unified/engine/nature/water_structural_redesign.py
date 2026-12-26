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
                lambda u,v:-.025+.008*math.sin(8*u+13*v)+.004*math.sin(23*u-17*v))
    left=strip("LeftBank",[(y,c-w*1.25,w*.46) for y,c,w in stations],
               lambda u,v:-.025+.25*(1-u)**1.6+.008*math.sin(v*13)*(1-u))
    right=strip("RightBank",[(y,c+w*1.25,w*.46) for y,c,w in stations],
                lambda u,v:-.025+.25*u**1.6+.008*math.sin(v*13)*u)
    return {"bed":bed,"water":water,"left_bank":left,"right_bank":right,
            "water_alpha":.24,"water_ior":1.333,
            "photo_pbr_required":True}

def waterfall():
    ribbons=[]
    # Four overlapping turbulent sheets rather than thirteen wire-like streams.
    # Width changes, folds and offsets produce a broken natural waterfall edge.
    for k in range(4):
        stations=[]
        for j in range(44):
            v=j/43
            lateral=(k-1.5)*.27+.08*math.sin(9*v+k*1.8)
            width=.24*(.72+.22*math.sin(v*15+k*1.9)+.13*math.cos(v*29+k))
            stations.append((.12*v+.045*math.sin(v*11+k),lateral,max(.09,width)))
        ribbons.append(strip("TurbulentSheet_%02d"%k,stations,
                            lambda u,v:1.55-2.2*v+.045*math.sin(24*v+u*8+k)
                            +.028*math.sin(47*v+u*21+k*2),
                            segments=14))
    # Break up the continuous curtain: each flow has distinct lateral gaps and
    # an irregular width profile rather than forming a single fabric sheet.
    spray=[]
    for k in range(57):
        # Deterministic irregular scatter, no concentric/golden-angle rings.
        x=.91*math.sin(k*2.713+.37)*math.sqrt((k+.7)/57)
        y=.18+.44*math.sin(k*1.917+1.3)*math.sqrt((k+.4)/57)
        size=.026+.062*(.5+.5*math.sin(k*4.17))
        height=-.635+.018*math.sin(k*1.83)
        verts=[]
        for i in range(7):
            a=math.tau*i/7
            radial=size*(.64+.36*math.sin(k*1.31+i*2.2))
            verts.append((x+radial*math.cos(a),y+radial*.66*math.sin(a),height))
        spray.append({"name":"FoamPatch_%02d"%k,
                      "vertices":verts,"faces":[tuple(range(7))]})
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
    shallow=shallows()
    check(shallow);check(waterfall())
    # The banks must reach the water surface without exposing a dark gap.
    # Compare the actual shared station boundaries, not just mesh existence.
    water=shallow["water"]["vertices"]
    left=shallow["left_bank"]["vertices"]
    right=shallow["right_bank"]["vertices"]
    count=13
    for j in range(33):
        wl=water[j*count];wr=water[j*count+12]
        # The bank inner edge must cover the water edge horizontally, and
        # vertical separation must be small enough for the waterline.
        li=left[j*count+12];ri=right[j*count]
        assert li[0]>=wl[0]-.20,(j,"left shoreline gap",li,wl)
        assert ri[0]<=wr[0]+.20,(j,"right shoreline gap",ri,wr)
        assert abs(li[2]-wl[2])<.055,(j,"left shoreline elevation",li,wl)
        assert abs(ri[2]-wr[2])<.055,(j,"right shoreline elevation",ri,wr)
    return True

if __name__=="__main__":
    validate()
    print("STRUCTURAL_TOPOLOGY_OK; VISUAL_APPROVAL_REQUIRED")
