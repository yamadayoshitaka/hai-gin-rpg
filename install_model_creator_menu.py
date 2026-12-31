"""Insert only the new DEV2 character tool. No git/CI/publication side effects."""
import argparse, re, shutil
from pathlib import Path
ENTRY='<a href="./character-model-creator.html">人物モデル作成<small>顔画像インポート → GLB生成 → 登録・削除</small></a>'
ASSETS=('character-model-creator.html','character-model-creator.mjs','character-model-preview.html','model-creator-api.mjs')
OLD=re.compile(r'<a\s+href="\./dev2-face-regression-viewer\.html">.*?</a>',re.S)
def menu(text):
    if 'SILVER REIGN' not in text or 'DEV2' not in text or text.count('</nav>')!=1:raise ValueError('DEV2 menu required')
    if './character-model-creator.html' in text:
        if OLD.search(text):return OLD.sub('',text,count=1)
        return text
    if OLD.search(text):return OLD.sub(ENTRY,text,count=1)
    return text.replace('</nav>',ENTRY+'</nav>',1)
def install(source,integrated,dry_run=False):
    src=Path(source).resolve();dest=Path(integrated).resolve()/'dev2/index.html'
    text=dest.read_text(encoding='utf-8');updated=menu(text)
    if any(not (src/n).is_file() for n in ASSETS):raise FileNotFoundError('Missing model creator assets')
    if not dry_run:
        for n in ASSETS:shutil.copyfile(src/n,dest.parent/n)
        dest.write_text(updated,encoding='utf-8')
    return {'changed':text!=updated,'files':ASSETS,'dry_run':dry_run}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--source-root',required=True);p.add_argument('--integrated-root',required=True);p.add_argument('--dry-run',action='store_true')
    a=p.parse_args();print(install(a.source_root,a.integrated_root,a.dry_run))
