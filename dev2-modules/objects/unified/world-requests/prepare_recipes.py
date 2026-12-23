"""Original modular field structures as data input to the existing shared generator."""
import json,math,sys
from pathlib import Path
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
def part(i,c,s,m,**extra):return dict(id=i,centerM=c,sizeM=s,materialId=m,**extra)
def request(id,name,parts,dimensions,role):
    return dict(schemaVersion=1,assetId=id,name=name,domain="object",categoryId="building",mode="structured_prototype",reviewRequired=True,
        inferredFields=[dict(field="shape",reason="original parametric modular field structure; visual review required")],
        parts=parts,actions=[],dimensions=dimensions,placementRole=role)
# Two-metre repeat unit: joint at ends, one centred post, two rails, stone foot.
rail=[part("stone_base",[0,0,.12],[.26,.34,.24],"STONE_GREY_DRAFT",bevelM=.025),
      part("post",[0,0,.61],[.16,.16,1.0],"WOOD_DARK_OAK",bevelM=.018),
      part("cap",[0,0,1.15],[.22,.22,.10],"METAL_DARK_IRON",bevelM=.015),
      part("upper_rail",[0,0,.95],[2,.14,.16],"WOOD_DARK_OAK",bevelM=.022),
      part("lower_rail",[0,0,.50],[2,.12,.14],"WOOD_DARK_OAK",bevelM=.018),
      part("joint_left",[-.92,0,.95],[.12,.18,.18],"METAL_DARK_IRON",bevelM=.012),
      part("joint_right",[.92,0,.95],[.12,.18,.18],"METAL_DARK_IRON",bevelM=.012)]
# Actual hollow rock passage, not a black facade. Independent wedge volumes
# leave the interior open; separate floors and walls support collision.
segments=9;depth=10.0;inner=2.20;outer=3.25;wall=1.05;spring=1.25
cave=[part("cave_floor",[0,0,-.12],[4.4,depth,.24],"STONE_GREY_DRAFT",bevelM=.025)]
for seg in range(5):
    y0=-depth/2+2*seg;y1=y0+2
    for j in range(segments):
        a=math.pi*j/segments;b=math.pi*(j+1)/segments
        def xy(t,r,dy):return [r*math.cos(t),dy,spring+r*math.sin(t)]
        # Shared seam vertices; inner radius fixed, outside irregular (continuous across sections).
        def r(t,y):return outer+.16*math.sin(t*5+y*.7)+.09*math.cos(t*8-y*.43)
        v=[xy(a,inner,y0),xy(b,inner,y0),xy(b,r(b,y0),y0),xy(a,r(a,y0),y0),
           xy(a,inner,y1),xy(b,inner,y1),xy(b,r(b,y1),y1),xy(a,r(a,y1),y1)]
        mins=[min(vv[k] for vv in v) for k in range(3)];maxs=[max(vv[k] for vv in v) for k in range(3)]
        c=[(a+b)/2 for a,b in zip(mins,maxs)];s=[b-a+.002 for a,b in zip(mins,maxs)]
        vertices=[[vv[k]-c[k] for k in range(3)] for vv in v]
        cave.append(part(f"arch_{seg}_{j}",c,s,"STONE_GREY_DRAFT" if (seg+j)%3 else "SLATE_DRAFT",
            shape="indexed_mesh",verticesM=vertices,faces=[[0,3,2,1],[4,5,6,7],[0,1,5,4],[1,2,6,5],[2,3,7,6],[3,0,4,7]]))
    for side,sign in [('left',-1),('right',1)]:
        cave.append(part(f"wall_{side}_{seg}",[sign*(inner+wall/2),(y0+y1)/2,spring/2],[wall,2,spring],
            "STONE_GREY_DRAFT",bevelM=.035))
for q in [request("FIELD_GUARDRAIL_001","街道ガードレール（木・鉄・石）",rail,{"widthM":2,"depthM":.34,"heightM":1.2},"road_guardrail"),
          request("FIELD_CAVE_TUNNEL_001","岩の洞窟（通行可能トンネル候補）",cave,{"widthM":6.9,"depthM":10,"heightM":4.8},"cave_tunnel")]:
    (out/(q["assetId"]+".json")).write_text(json.dumps(q,ensure_ascii=False,indent=2)+"\n")
