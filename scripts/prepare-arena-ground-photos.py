"""Optional, offline-at-runtime CC0 ground materials. No paid service or remote runtime fetching."""
import concurrent.futures, io, json, re, urllib.request
from pathlib import Path
from PIL import Image
ASSETS = {"leafy_grass":2.0,"forest_floor":2.1,"park_dirt":2.0,"grassy_cobblestone":2.0,"cobblestone_floor_001":2.4,"snow_02":2.0,"sand_03":2.0}
ROOT=Path("pages-dist/assets/arena-ground")
ROOT.mkdir(parents=True,exist_ok=True)
def fetch(url):
    req=urllib.request.Request(url,headers={"User-Agent":"HaiGinRPG-CC0-material-import/1.0"})
    with urllib.request.urlopen(req,timeout=15) as res:
        data=res.read(12*1024*1024+1)
    if len(data)>12*1024*1024: raise ValueError("material exceeds limit")
    return data
def stage(item):
    ident,metres=item
    try:
        try: files=json.loads(fetch("https://api.polyhaven.com/files/"+ident))
        except Exception: files={}
        def load(channel):
            url=files.get(channel,{}).get("1k",{}).get("jpg",{}).get("url")
            if not url: url=f"https://dl.polyhaven.org/file/ph-assets/Textures/jpg/1k/{ident}/{ident}_{channel}_1k.jpg"
            if not url.startswith("https://dl.polyhaven.org/"): raise ValueError("unexpected source URL")
            img=Image.open(io.BytesIO(fetch(url)))
            img.load()
            return img.resize((1024,1024),Image.Resampling.LANCZOS)
        diffuse=load("diff").convert("RGB")
        relief=load("disp").convert("L")
        rough=load("rough").convert("L")
        diffuse.save(ROOT/(ident+"-color.webp"),quality=88,method=4)
        Image.merge("RGB",(relief,rough,relief)).save(ROOT/(ident+"-surface.webp"),lossless=True,method=4)
        return {"id":ident,"widthMetres":metres,"source":"https://polyhaven.com/a/"+ident,"license":"CC0-1.0"}
    except Exception as e:
        print("Photo material unavailable, procedural fallback:",ident,str(e))
        return None
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as pool:
    staged=[x for x in pool.map(stage,ASSETS.items()) if x]
(ROOT/"manifest.json").write_text(json.dumps(staged,ensure_ascii=False,indent=2),encoding="utf-8")
page=Path("pages-dist/body-action-studio.html")
html=page.read_text(encoding="utf-8")
tag='<meta name="arena-photo-ground" content="'+','.join(x["id"] for x in staged)+'">'
html=html.replace("<head>","<head>"+tag,1)
page.write_text(html,encoding="utf-8")
print("CC0 photo materials staged:",[x["id"] for x in staged])
