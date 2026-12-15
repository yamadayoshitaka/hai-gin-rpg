"""Retire the duplicate public castle-infiltration entry, keeping shared runtimes."""
import html
import re
import sys
from pathlib import Path

RETIRED = ("world-castle-entry.html", "world-action-castle.html")
# Only standalone launch controls; do not remove in-game stealth/action commands.
LAUNCH_LABEL = re.compile(r"^(?:城(?:[・･\s]*)(?:潜入|潜伏)(?:[・･\s]*(?:探索|ビューア|ビューワー|ビューアー|テスト|起動))?|城潜入専用ビューア)(?:を開く)?$")
CONTROL = re.compile(r"<(a|button)\b([^>]*)>(.*?)</\1\s*>", re.I | re.S)
SCRIPT = re.compile(r"<script\b[^>]*>.*?</script\s*>", re.I | re.S)
ATTR_ROUTE = re.compile(r"""(?:href|onclick|data-(?:url|href|target|route))\s*=\s*(?:"[^"]*"|'[^']*'|[^\s>]+)""", re.I)
def retire_markup(source):
    removed = []
    def strip_control(m):
        label = html.unescape(re.sub(r"<[^>]*>", "", m[3])).strip()
        label = re.sub(r"^[^\w\u3000-\u9fff]+", "", label).strip()
        route = any(name in attr.group(0) for attr in ATTR_ROUTE.finditer(m[2]) for name in RETIRED)
        if route or LAUNCH_LABEL.fullmatch(label):
            removed.append(label)
            return ""
        return m.group(0)
    # Do not interpret literal HTML templates inside JavaScript as page markup.
    chunks = SCRIPT.split(source)
    scripts = SCRIPT.findall(source)
    result = []
    for i, chunk in enumerate(chunks):
        result.append(CONTROL.sub(strip_control, chunk))
        if i < len(scripts):
            result.append(scripts[i])
    source = "".join(result)
    # Internal action launch calls survive through the canonical shared runtime.
    source = source.replace("world-action-castle.html", "stage-asset-viewer.html")
    source = source.replace("world-castle-entry.html", "silver-reign-field.html")
    source = source.replace("本城と城下町・潜入", "本城と城下町")
    return source, removed

def retire(root):
    root = Path(root)
    for name in ("stage-asset-viewer.html", "body-action-studio.html", "silver-reign-field.html"):
        if not (root / name).is_file():
            raise RuntimeError("Missing retained viewer: " + name)
    deleted = []
    for name in RETIRED:
        p = root / name
        if p.exists():
            p.unlink()
            deleted.append(name)
    modified = {}
    for p in sorted(root.glob("*.html")):
        raw = p.read_text(encoding="utf-8")
        cleaned, removed = retire_markup(raw)
        if raw != cleaned:
            p.write_text(cleaned, encoding="utf-8")
            modified[p.name] = removed
    # Dynamic controls can be recreated by older JS after static markup cleanup.
    guard = r"""<script id="retired-castle-launch-guard">(()=>{const label=/^(?:城[・･\\s]*(?:潜入|潜伏)(?:[・･\\s]*(?:探索|ビューア|ビューワー|ビューアー|テスト|起動))?|城潜入専用ビューア)(?:を開く)?$/;let queued=false;function clean(){queued=false;for(const el of document.querySelectorAll('button,a,[role="button"]')){const t=(el.textContent||'').trim().replace(/^[^\\p{L}\\p{N}]+/u,'');if(label.test(t))el.remove();}for(const el of document.querySelectorAll('option'))if(el.textContent==='本城と城下町・潜入')el.textContent='本城と城下町';}function schedule(){if(!queued){queued=true;requestAnimationFrame(clean);}}clean();new MutationObserver(records=>{if(records.some(r=>r.addedNodes.length))schedule();}).observe(document.body||document.documentElement,{childList:true,subtree:true});})();</script>"""
    for name in ("index.html","game.html","body-action-studio.html","stage-asset-viewer.html","silver-reign-field.html"):
        p=root/name
        if not p.is_file():continue
        raw=p.read_text()
        # Only real full pages, not minimal fixtures used by the unit test.
        if "<html" not in raw.lower() or "retired-castle-launch-guard" in raw:continue
        if "</body>" in raw:raw=raw.replace("</body>",guard+"</body>",1)
        elif "</html>" in raw:raw=raw.replace("</html>",guard+"</html>",1)
        else:raw+=guard
        p.write_text(raw)
    assert all(not (root / name).exists() for name in RETIRED)
    print("Retired duplicate castle pages:", deleted, "removed launch controls:", modified)
    return modified

def self_test():
    from tempfile import TemporaryDirectory
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name in RETIRED:
            (root / name).write_text("duplicate", encoding="utf-8")
        (root / "stage-asset-viewer.html").write_text('<button id="cover">壁張り付き</button><button>しゃがむ</button>', encoding="utf-8")
        (root / "body-action-studio.html").write_text('<button>実戦テスト</button><a href="world-castle-entry.html">城・潜伏探索</a>', encoding="utf-8")
        (root / "silver-reign-field.html").write_text('<button onclick="go()">城潜入ビューア</button><button>アクション</button><script>const route="./world-action-castle.html";</script>', encoding="utf-8")
        retire(root)
        assert (root / "stage-asset-viewer.html").read_text() == '<button id="cover">壁張り付き</button><button>しゃがむ</button>'
        assert (root / "body-action-studio.html").read_text() == '<button>実戦テスト</button>'
        assert (root / "silver-reign-field.html").read_text() == '<button>アクション</button><script>const route="./stage-asset-viewer.html";</script>'
        assert retire(root) == {}
    print("Castle entry retirement checks passed")

if __name__ == "__main__":
    if sys.argv[1:] == ["--test"]:
        self_test()
    elif len(sys.argv) == 2:
        retire(Path(sys.argv[1]))
    else:
        raise SystemExit("usage: retire_castle_entry.py PAGES_ROOT | --test")
