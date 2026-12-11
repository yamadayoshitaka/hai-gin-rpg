"""Prepare three independent, identity-locked ChatGPT image tasks.
This module does not call a paid image API or claim to create chat tabs.
"""
import argparse,base64,hashlib,html,json,re,shutil,io,zipfile
from functools import lru_cache
from pathlib import Path
from PIL import Image,ImageOps
ROOT=Path("assets/face-jobs")
T=Path("tools/face-reconstruction/templates/three-sheet-v1/manifest.json")
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def gitblob(p):
    b=p.read_bytes();return hashlib.sha1(("blob "+str(len(b))+"\0").encode()+b).hexdigest()
def load(p):return json.loads(p.read_text())
def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+"\n")
@lru_cache(maxsize=1)
def lucia_layout_templates():
    """Reassemble actual P503 Lucia source cells for layout reference ONLY."""
    root=ROOT/"lucia"
    parts=sorted((root/"three-sheet-v1/p503-native").glob("part-*.b64"))
    assert parts,"missing actual Lucia template source package"
    raw=base64.b64decode("".join(p.read_text().strip() for p in parts),validate=True)
    t=load(T);result={}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        m=json.loads(z.read("candidate_manifest.json"))
        assert m["character"]=="lucia" and m["identity_sha256"]==sha(root/"source.webp")
        for sheet,spec in t["sheets"].items():
            canvas=Image.new("RGB",(1536,1536),(100,100,100))
            cells=[]
            for slot in spec["slots"]:
                key=sheet+"/"+slot["id"];r=m["slots"][key]
                b=z.read(r["path"]);assert hashlib.sha256(b).hexdigest()==r["sha256"]
                with Image.open(io.BytesIO(b)) as im:
                    assert im.format=="PNG" and list(im.size)==r["native_size"]
                    a=im.convert("RGBA")
                x0,y0,x1,y1=[round(v*1536) for v in slot["box"]]
                a=ImageOps.contain(a,(x1-x0,y1-y0),Image.Resampling.LANCZOS)
                canvas.paste(a,(x0+(x1-x0-a.width)//2,y0+(y1-y0-a.height)//2),a)
                cells.append({"slot":key,"source_png_sha256":r["sha256"],"native_size":r["native_size"],"layout_box":slot["box"]})
            buf=io.BytesIO();canvas.save(buf,format="PNG")
            data=buf.getvalue()
            result[sheet]=(data,{"role":"layout_only_never_identity","source_character":"lucia","source_package_sha256":hashlib.sha256(raw).hexdigest(),"sha256":hashlib.sha256(data).hexdigest(),"kind":"actual_P503_native_cells_reassembled_in_current_manifest_layout","cells":cells})
    return result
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
MANUALS=(Path("AGENTS.md"), *(T.parents[2]/n for n in ("SKILL.md","IMAGE_TEMPLATE.md","P529_CHARACTER_BATCH.md","P532_DUAL_REFERENCE.md","P533_FREE_SUPERRES.md")), T)
def manual_bundle(out):
    records=[]
    for p in MANUALS:
        if not p.is_file():
            raise FileNotFoundError("MANDATORY_MANUAL_MISSING: "+str(p))
        data=p.read_bytes()
        if not data.decode("utf-8").strip():
            raise ValueError("MANDATORY_MANUAL_EMPTY: "+str(p))
        target=out/"manuals"/p.name
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(data)
        records.append({"repository_path":p.as_posix(),"bundle_path":target.relative_to(out).as_posix(),"sha256":sha(p)})
    write(out/"manual_review_required.json",{"manuals":records,"agent_read_confirmation_required":True,"agent_read_confirmed":False,"image_attachment_confirmation_required":True})
    return records
def prepare(name,out,only=None):
    manuals=manual_bundle(out)
    profile,p=resolve(name);t=load(T);identity=sha(p)
    common={"character_id":profile["id"],"name_ja":profile.get("name_ja",profile["id"]),"identity_path":p.as_posix(),"identity_sha256":identity,"identity_git_blob":gitblob(p),"template_sha256":sha(T),"template_schema":t["schema"],"required_manuals":manuals,"manual_review_required":True,"manual_review_confirmed":False}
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
    templates=lucia_layout_templates()
    for key,v in t["sheets"].items():
        if only and key!=only:continue
        slots=[{"id":s["id"],"box":s["box"],"allow_absent":s["allow_absent"],"state":registry["slots"].get(key+"/"+s["id"],{}).get("state","missing")} for s in v["slots"]]
        pending=[s["id"] for s in slots if s["state"] not in ("approved","absent")]
        body=[
            "生成前必須: manual_review_required.json と manuals/ の全ファイルを実際に読み、現在の登録状況と未承認枠を確認する。未取得なら停止。",
            "生成は今回指定する人物・資料種別だけ。進捗表、説明ポスター、別人物、別資料は生成禁止。進捗は画像外の文章で報告。未承認枠がなければ生成しない。",
            "画像A: 添付の template_lucia_"+key+".png はリュシアの実制作セルを固定配置した見本。構図・角度・配置・倍率・背景・照明・セル数だけを参照する。",
            "画像B: 登録済み本人原画 identity"+p.suffix.lower()+" を必ず画像参照として添付する。顔・骨格・年齢・性別・髪型・髭・装飾はBのみを参照する。",
            "画像Aの制作資料フォーマットを維持し、描かれる人物だけを画像Bの本人に変更してください。Aの人物性を移植しない。1回の出力は1人物・1資料種別のみ。",
            "AとBの実ファイル両方が生成器へ添付されたことを確認できない場合は画像生成済みと扱わない。",
            "キャラクター: "+common["name_ja"]+" ("+common["character_id"]+")",
            "原画 SHA256: "+identity,
            "今回の制作資料: "+titles[key]+" / "+v["filename"],
            notes[key],
            "髪単体の場合: 顔・肌・頭皮・耳・首・衣服・文字なし。Assyの場合: 顔と髪の統合状態。",
            "人物ルール: "+" / ".join(profile.get("appearance_rules",[])),
            "固定レイアウト: "+v["layout"],
            "全スロットIDと正規化座標（x0,y0,x1,y1）:",
            *[s["id"]+" "+json.dumps(s["box"])+(" 非適用可" if s["allow_absent"] else "") for s in slots],
            "未承認枠: "+(", ".join(pending) if pending else "なし"),
            "まず固定レイアウト1枚を生成。タイトルや枠線は画像領域に重ねない。角度、左右、人物性、欠損を検査する。",
            "元セル寸法を記録し、512px未満のみでは不合格にしない。無料FSRCNN x4で超解像し長辺4096へ変換後、輪郭・色差・本人性・内容を検査。不合格セルのみ再生成。補完は観測済みの原寸情報と区別する。",
            "既に承認済みのセルは上書きしない。推定した不可視形状は未検証と明示。",
            "これは画像制作依頼であり、画像生成や登録が完了したことを意味しない。"
        ]
        prompt="\n".join(body)
        folder=out/key;folder.mkdir(exist_ok=True);(folder/"prompt.txt").write_text(prompt)
        data,proof=templates[key];layout=folder/("template_lucia_"+key+".png");layout.write_bytes(data)
        assert sha(layout)==proof["sha256"]
        write(folder/"layout_reference.json",proof)
        job={**common,"stage":key,"title":titles[key],"reference_file":source.name,"layout_reference":key+"/"+layout.name,"layout_reference_sha256":proof["sha256"],"reference_attachment_verified":False,"required_image_attachments":[key+"/"+layout.name,source.name],"expected_output":v["filename"],"slots":slots,"pending_slots":pending,"status":"AWAITING_IMAGE_GENERATION" if pending else "REGISTRATION_COMPLETE","image_generated":False}
        write(folder/"request.json",job)
        jobs.append((job,prompt))
    write(out/"generation_requests.json",{**common,"requests":[j for j,_ in jobs],"generation_started":False,"geometry_started":False})
    # Local, self-contained handoff with real tabs. Each tab is an
    # independent request, not an independent ChatGPT session.
    buttons="".join('<button type="button" data-tab="'+j["stage"]+'">'+html.escape(j["title"])+'</button>' for j,_ in jobs)
    sections="".join('<section id="'+j["stage"]+'"><h2>'+html.escape(j["title"])+'</h2><p>未承認 '+str(len(j["pending_slots"]))+' / '+str(len(j["slots"]))+'</p><p>出力: '+j["expected_output"]+'</p><p>画像A（構図のみ）</p><img src="'+j["layout_reference"]+'" alt="リュシア構図見本"><p><a href="'+j["layout_reference"]+'" download>画像Aを保存</a>　画像Bは上の本人原画。両方を画像生成器に添付する。</p><textarea readonly>'+html.escape(prompt)+'</textarea><p><a href="'+j["stage"]+'/prompt.txt" download>生成依頼を保存</a></p></section>' for j,prompt in jobs)
    (out/"three_tabs.html").write_text('<!doctype html><html lang="ja"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>3資料生成依頼</title><style>body{font:16px system-ui,sans-serif;max-width:960px;margin:24px auto;padding:0 16px;background:#14171d;color:#eee}nav{display:flex;gap:6px;flex-wrap:wrap}button{padding:10px;border-radius:8px;cursor:pointer}button[aria-selected=true]{background:#c8ddff}img{max-height:260px;max-width:100%;object-fit:contain}textarea{width:100%;min-height:320px;box-sizing:border-box;background:#20252d;color:#eee;padding:10px}a{color:#9fc8ff}section[hidden]{display:none}</style><h1>'+html.escape(common["name_ja"])+' — 3資料生成依頼</h1><p>同じ登録原画を3系統に使用。実画像生成は未実行。先に <a href="manual_review_required.json">必須マニュアル一覧</a> を取得し manuals/ の全資料を読む。</p><img src="'+source.name+'" alt="登録本人原画"><p><a href="'+source.name+'" download>共通原画</a></p><nav>'+buttons+'</nav>'+sections+'<script>const bs=[...document.querySelectorAll("button[data-tab]")];function show(id){for(const b of bs)b.setAttribute("aria-selected",String(b.dataset.tab===id));for(const s of document.querySelectorAll("section"))s.hidden=s.id!==id}for(const b of bs)b.onclick=()=>show(b.dataset.tab);if(bs.length)show(bs[0].dataset.tab)</script></html>')
    print("P498_REQUESTS_READY",common["character_id"],identity,[(j["stage"],len(j["pending_slots"])) for j,_ in jobs],flush=True)
def main():
    p=argparse.ArgumentParser();p.add_argument("character");p.add_argument("--out",type=Path,required=True);p.add_argument("--stage",choices=("bald","hair","assy"));a=p.parse_args();prepare(a.character,a.out,a.stage)
if __name__=="__main__":main()
