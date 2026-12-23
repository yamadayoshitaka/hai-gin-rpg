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
q=request("FIELD_GUARDRAIL_001","街道ガードレール（木・鉄・石）",rail,{"widthM":2,"depthM":.34,"heightM":1.2},"road_guardrail")
(out/(q["assetId"]+".json")).write_text(json.dumps(q,ensure_ascii=False,indent=2)+"\n")
