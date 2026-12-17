import hashlib,json,pathlib,urllib.request,urllib.parse,zipfile,io,re,html
from html.parser import HTMLParser
class Links(HTMLParser):
    def __init__(self):
        super().__init__(); self.urls=[]; self.links=[]
    def handle_starttag(self,tag,attrs):
        if tag=='a':
            href=dict(attrs).get('href','')
            if href:self.links.append(href)
            if urllib.parse.urlsplit(href).path.lower().endswith('.zip'):self.urls.append(href)
def official_zip(page):
    with urllib.request.urlopen(urllib.request.Request(page,headers={'User-Agent':'Mozilla/5.0'}),timeout=60) as r:
        parser=Links(); body=r.read(2*1024*1024).decode('utf-8','replace'); parser.feed(body)
        parser.urls.extend(html.unescape(u) for u in re.findall(r'''["']([^"'<>\s]+\.zip(?:\?[^"'<>\s]*)?)["']''',body,re.I))
    urls=list(dict.fromkeys(urllib.parse.urljoin(page,u) for u in parser.urls))
    urls=[u for u in urls if urllib.parse.urlsplit(u).scheme=='https' and urllib.parse.urlsplit(u).hostname in ('kenney.nl','www.kenney.nl')]
    if len(urls)!=1:
        raise ValueError('Expected one official ZIP link, found '+str(urls)+'; page links: '+str(parser.links[:80]))
    return urls[0]
sources=json.loads(pathlib.Path("data/audio-source-manifest.json").read_text())
out=pathlib.Path("generated/audio-discovery")
out.mkdir(parents=True,exist_ok=True)
report=[]
for item in sources:
    if not item.get("package") or not all(item.get(k) is True for k in ("licenseVerified","commercialUse","redistributionAllowed")):
        continue
    try:
        url=official_zip(item["sourceUrl"]) if urllib.parse.urlsplit(item["sourceUrl"]).hostname in ("kenney.nl","www.kenney.nl") else item["downloadUrl"]
        if not url.startswith("https://"):raise ValueError("HTTPS required")
        with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0"}),timeout=60) as r:
            data=r.read(200*1024*1024+1)
        if len(data)>200*1024*1024:raise ValueError("Package too large")
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            files=[{"member":v.filename,"bytes":v.file_size} for v in z.infolist() if not v.is_dir() and pathlib.PurePosixPath(v.filename).suffix.lower() in {".ogg",".wav",".mp3",".flac",".m4a"}]
        report.append({"id":item["id"],"sha256":hashlib.sha256(data).hexdigest(),"downloadUrl":url,"files":files,"status":"pending_member_mapping"})
    except Exception as e:
        report.append({"id":item["id"],"status":"error","error":str(e)})
(out/"package-inventory.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(json.dumps(report,ensure_ascii=False,indent=2))
if not report or any(x["status"]=="error" for x in report):raise SystemExit(1)
