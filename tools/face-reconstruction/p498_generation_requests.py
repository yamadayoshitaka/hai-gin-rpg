"""Prepare three independent, identity-locked ChatGPT image tasks.
This module does not call a paid image API or claim to create chat tabs.
"""
import argparse,base64,hashlib,html,json,re,shutil
from pathlib import Path
from PIL import Image
ROOT=Path("assets/face-jobs")
T=Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gitblob(p):
    b=p.read_bytes();return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
def load(p):return json.loads(p.read_text())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
def resolve(name):
    name=name.strip()
    profiles=[load(p) for p in sorted((ROOT/"characters").glob("*_profile.json"))]
    matched=[p for p in profiles if name in (p.get("id"),p.get("name_ja"))]
    assert len(matched)<=1,"ambiguous character"
    if matched:
        profile=matched[0];identity=profile.get("identity_source")
        assert identity and identity.get("path"),"registered original missing; stop"
        p=Path(identity["path"])
        assert p.is_file() and p.resolve().is_relative_to(ROOT.resolve()),"registered original unavailable"
        assert identity.get("git_blob") and gitblob(p)==identity["git_blob"],"registered original blob mismatch; review required"
    else:
        assert re.fullmatch(r"[A-Za-z0-9_-]+",name),"unknown character name"
        p=ROOT/name/"source.webp";assert p.is_file(),"registered original missing; stop"
        profile={"id":name,"name_ja":name,"appearance_rules":["本人原画を維持"],"reference_policy":"本人原画最優先。未知の特徴は要確認。"}
    with Image.open(p) as im:im.load();assert min(im.size)>=128,"invalid original"
    return profile,p
def prepare(name,out,only=None):
    profile,p=resolve(name);t=load(T);identity=sha(p)
    common={"character_id":profile["id"],"name_ja":profile.get("name_ja",profile["id"]),"identity_path":p.as_posix(),"identity_sha256":identity,"identity_git_blob":gitblob(p),"template_sha256":sha(T),"template_schema":t["schema"]}
    source=out/("identity"+p.suffix.lower());out.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,source)
    assert sha(source)==identity
    registry_path=ROOT/profile["id"]/"three-sheet-v1"/"registry.json"
    registry=load(registry_path) if registry_path.exists() else {"slots":{}}
    if registry_path.exists():
        assert registry["template_sha256"]==common["template_sha256"]
        assert registry["character"]==common["character_id"]
        assert registry.get("identity_sha256")==identity,"existing slot registry is not bound to this original; migrate/review explicitly"
    titles={"bald":"スキンヘッド・顔パーツ","hair":"髪単体・装飾パーツ","assy":"Assy・接合・表情・口形"}
    notes={"bald":"髪を取り除いた本人の頭部。顔立ち、年齢、骨格、目の色、肌色は維持。眼球、まぶた、鼻、唇、耳を独立して観察可能にする。","hair":"本人の髪型を頭部なしで再現。毛流れ、前髪、左右横髪、後頭部、うなじ、生え際、結髪と原画に存在する装飾を独立資料化する。存在しない装飾を追加しない。","assy":"同じ本人の完成頭部。顔・髪・装飾の取付位置と重なりを示す。表情・口形は人物性を維持。視認できない口腔等は推定資料として扱う。"}
    jobs=[]
    for key,v in t["sheets"].items():
        if only and key!=only:continue
        slots=[{"id":s["id"],"box":s["box"],"allow_absent":s["allow_absent"],"state":registry["slots"].get(key+"/"+s["id"],{}).get("state","missing")} for s in v["slots"]]
        pending=[s["id"] for s in slots if s["state"] not in ("approved","absent")]
        body=[
            "登録済み本人原画 identity"+p.suffix.lower()+" を必ず画像参照として添付し、別人を新規デザインしない。",
            "キャラクター: "+common["name_ja"]+" ("+common["character_id"]+")",
            "原画 SHA256: "+identity,
            "今回の制作資料: "+titles[key]+" / "+v["filename"],
            notes[key],
            "人物ルール: "+" / ".join(profile.get("appearance_rules",[])),
            "固定レイアウト: "+v["layout"],
            "全スロットIDと正規化座標（x0,y0,x1,y1）:",
            *[s["id"]+" "+json.dumps(s["box"])+(" 非適用可" if s["allow_absent"] else "") for s in slots],
            "未承認枠: "+(", ".join(pending) if pending else "なし"),
            "まず固定レイアウト1枚を生成。タイトルや枠線は画像領域に重ねない。角度、左右、人物性、欠損を検査する。",
            "各セルの実解像度は最低512px、推奨1024px。足りなければ該当セルのみ原画付きで再生成。拡大補間は実解像度とみなさない。",
            "既に承認済みのセルは上書きしない。推定した不可視形状は未検証と明示。",
            "これは画像制作依頼であり、画像生成や登録が完了したことを意味しない。"
        ]
        prompt="\n".join(body)
        folder=out/key;folder.mkdir(exist_ok=True);(folder/"prompt.txt").write_text(prompt)
        job={**common,"stage":key,"title":titles[key],"reference_file":source.name,"expected_output":v["filename"],"slots":slots,"pending_slots":pending,"status":"AWAITING_IMAGE_GENERATION" if pending else "REGISTRATION_COMPLETE","image_generated":False}
        write(folder/"request.json",job)
        jobs.append((job,prompt))
    write(out/"generation_requests.json",{**common,"requests":[j for j,_ in jobs],"generation_started":False,"geometry_started":False})
    # Local, self-contained handoff with real tabs. Each tab is an
    # independent request, not an independent ChatGPT session.
    buttons="".join('<button type="button" data-tab="'+j["stage"]+'">'+html.escape(j["title"])+'</button>' for j,_ in jobs)
    sections="".join('<section id="'+j["stage"]+'"><h2>'+html.escape(j["title"])+'</h2><p>未承認 '+str(len(j["pending_slots"]))+' / '+str(len(j["slots"]))+'</p><p>出力: '+j["expected_output"]+'</p><textarea readonly>'+html.escape(prompt)+'</textarea><p><a href="'+j["stage"]+'/prompt.txt" download>生成依頼を保存</a></p></section>' for j,prompt in jobs)
    (out/"three_tabs.html").write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>3資料生成依頼</title><style>body{font:16px system-ui,sans-serif;max-width:960px;margin:24px auto;padding:0 16px;background:#14171d;color:#eee}nav{display:flex;gap:6px;flex-wrap:wrap}button{padding:10px;border-radius:8px;cursor:pointer}button[aria-selected=true]{background:#c8ddff}img{max-height:260px;max-width:100%;object-fit:contain}textarea{width:100%;min-height:320px;box-sizing:border-box;background:#20252d;color:#eee;padding:10px}a{color:#9fc8ff}section[hidden]{display:none}</style><h1>'+html.escape(common["name_ja"])+' — 3資料生成依頼</h1><p>同じ登録原画を3系統に使用。実画像生成は未実行。</p><img src="'+source.name+'" alt="登録本人原画"><p><a href="'+source.name+'" download>共通原画</a></p><nav>'+buttons+'</nav>'+sections+'<script>const bs=[...document.querySelectorAll("button[data-tab]")];function show(id){for(const b of bs)b.setAttribute("aria-selected",String(b.dataset.tab===id));for(const s of document.querySelectorAll("section"))s.hidden=s.id!==id}for(const b of bs)b.onclick=()=>show(b.dataset.tab);if(bs.length)show(bs[0].dataset.tab)</script></html>')
    print("P498_REQUESTS_READY",common["character_id"],identity,[(j["stage"],len(j["pending_slots"])) for j,_ in jobs],flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("character");p.add_argument("--out",type=Path,required=True);p.add_argument("--stage",choices=("bald","hair","assy"));a=p.parse_args();prepare(a.character,a.out,a.stage)
if __name__=="__main__":main()
