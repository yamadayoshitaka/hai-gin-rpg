"""Integrate ONLY the DEV2 face viewer into a future approved integration tree.
Never invokes Git, Actions, publishing or modifies old environments.
"""
import argparse, re, shutil
from pathlib import Path
ENTRY='<a href="./dev2-face-regression-viewer.html">顔回帰ビューア<small>顔画像インポート → 採寸 → V13回帰 → GLB確認。</small></a>'
def install(source,integrated,dry_run=False):
    source=Path(source).resolve();root=Path(integrated).resolve()
    menu=root/'dev2/index.html';text=menu.read_text(encoding='utf-8')
    if 'SILVER REIGN' not in text or 'DEV2' not in text or text.count('</nav>')!=1:raise ValueError('Expected current DEV2 menu; no legacy menu edits')
    files=['dev2-face-regression-viewer.html','dev2-face-regression-viewer.js']
    if any(not (source/n).is_file() for n in files):raise FileNotFoundError('Viewer source files missing')
    if './dev2-face-regression-viewer.html' not in text:new=text.replace('</nav>',ENTRY+'</nav>',1)
    else:new=text
    if not dry_run:
        for n in files:shutil.copyfile(source/n,menu.parent/n)
        if new!=text:menu.write_text(new,encoding='utf-8')
    return {'target':'dev2/index.html','added_menu_entry':new!=text,'assets':files,'dry_run':dry_run}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--source-root',required=True);p.add_argument('--integrated-root',required=True);p.add_argument('--dry-run',action='store_true')
    a=p.parse_args();print(install(a.source_root,a.integrated_root,a.dry_run))
