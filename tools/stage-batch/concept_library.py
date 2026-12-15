"""Deterministic concept designs, not reference-image matches. Generate sources only for explicit concept targets."""
import copy,json,sys
from pathlib import Path

ARCHITECTURE={
"castle":["銀灰王城","山岳要塞","赤砂砦","海岸城塞","白亜宮殿","黒玄武城","森林王城","北方雪城","河畔城塞","古王朝宮殿"],
"house":["石造農家","木組み民家","白漆喰住宅","赤煉瓦住宅","二階商家","山村住宅","海辺の家","森林の家","職人住宅","中庭住宅"],
"inn":["街道の宿","石造旅籠","木組み旅館","中庭旅館","山岳宿","港の宿","騎士の宿","商人の宿","高級旅館","大衆酒場宿"],
"weapon_shop":["鍛冶工房","騎士武器店","弓具店","盾工房","甲冑店","軍需倉庫","山岳鍛冶店","港の武器店","宮廷武具店","傭兵装備店"],
"item_shop":["雑貨店","薬草店","錬金店","旅用品店","市場店舗","食料店","布革店","書物店","宝飾店","商会倉庫"],
"church":["村礼拝堂","尖塔教会","石造聖堂","巡礼教会","修道院礼拝堂","山岳聖堂","海辺教会","墓地礼拝堂","王室礼拝堂","大聖堂"],
"manor":["石造邸宅","煉瓦邸宅","木組み屋敷","中庭邸宅","狩猟館","庭園邸宅","湖畔邸宅","騎士館","商人邸宅","宮廷貴族館"],
}
OBJECTS={
"furniture":["食卓","書斎机","収納棚","椅子","長椅子","寝台","衣装棚","宝箱","カウンター","飾り棚"],
"lighting":["卓上燭台","三連燭台","床置燭台","壁灯","吊りランタン","街灯","シャンデリア","鉄籠灯","祭壇灯","門灯"],
"garden":["石鉢","花壇","噴水","石ベンチ","庭園像","井戸","生垣鉢","石柱","日時計","鳥の水盤"],
"shop":["商品棚","展示台","木箱棚","武器架","盾架","薬瓶台","布巻き棚","商品籠","計量台","売り台"],
}
BASE=Path(__file__).resolve().parents[2]/"assets/stage-source"
def definitions():
    from building_layout import PATTERNS
    for family,names in ARCHITECTURE.items():
        base=json.loads((BASE/("castle-grand-hall-design.json" if family=="castle" else family+"-design-1.json")).read_text())
        for i,name in enumerate(names):
            spec=copy.deepcopy(base);id=f"concept-{family}-{i+1:02d}"
            concept={"index":i,"name":name,"stone_tint":[[1,1,1],[.8,.85,.91],[1.15,.82,.62],[.84,.96,1],[1.16,1.14,1.04],[.65,.70,.78],[.88,1.05,.78],[1.10,1.16,1.23],[.85,.95,.95],[1.12,.97,.79]][i],"spire_height":[1,.70,.52,.83,1.25,.90,1.12,.78,1.02,1.40][i],"spire_sides":[64,16,8,32,48,12,40,24,56,64][i],"detail_style":i%5}
            spec.update(id=id,name=name,concept=concept,status="design_candidate")
            if family!="castle":
                pat=PATTERNS[family];spec["exterior"]=pat["exterior"][i%len(pat["exterior"])];spec["interior"]=pat["interior"][(i//2)%len(pat["interior"])]
                spec["roofPitch"]=[.24,.38,.29,.20,.42,.32,.17,.48,.26,.34][i];spec["windowSpacing"]=[3,4,5,3,4,5,4,3,5,4][i]
                w,d=base["footprint"];w+=2*(i%3);d+=2*((i//3)%3);spec["footprint"]=[w,d]
                floor=spec["floors"][0];floor["rooms"]=[{"id":"main","rect":[0,0,w,d]}];floor["height"]=3.4+.2*(i%4)
                offset=max(1,min(w-3,1+i%4));floor["exterior_openings"][0]["offset"]=offset;floor["interior_boundary_openings"][0]["offset"]=offset
                spec["roomDepthWeights"]=[[1,2,1],[2,1,2],[1,1,2],[2,2,1],[1,3,1]][i%5]
            yield {"id":id,"kind":"castle_design" if family=="castle" else "building","source":id+".json","concept_group":family},spec
    for family,names in OBJECTS.items():
        for i,name in enumerate(names):
            id=f"concept-{family}-{i+1:02d}"
            yield {"id":id,"kind":"prop","source":id+".json","concept_group":family},{"id":id,"name":name,"kind":"concept","family":family,"index":i,"seed":110+i}
def select(target):
    return [(j,s) for j,s in definitions() if target==j["id"] or target=="concept-"+j["concept_group"] or target=="concept-all"]
def prepare(target):
    rows=select(target)
    if not rows:raise ValueError("Unknown concept target: "+target)
    from building_layout import validate
    from castle_design_validate import validate as castle_validate
    for job,spec in rows:
        if job["kind"]=="building":validate(spec)
        if job["kind"]=="castle_design":
            errors=castle_validate(spec)
            if errors:raise ValueError(errors)
        (BASE/job["source"]).write_text(json.dumps(spec,ensure_ascii=False,indent=2))
    return [j for j,_ in rows]
if __name__=="__main__":
    target=sys.argv[1]
    jobs=prepare(target)
    print(json.dumps(jobs,ensure_ascii=False))
