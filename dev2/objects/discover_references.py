"""Discover reference sets without category-specific paths."""
import argparse
import json
import os
from pathlib import Path

def discover(root):
    root=Path(root).resolve()
    result=[]
    for directory,dirs,files in os.walk(root,followlinks=False):
        dirs[:]=sorted(d for d in dirs if not d.startswith(".") and d not in {"node_modules","__pycache__"})
        views={}
        for filename in sorted(files):
            p=Path(directory)/filename
            if p.is_symlink() or p.suffix.lower() not in {".png",".jpg",".jpeg",".webp"}:
                continue
            view=p.stem.lower()
            if view in {"front","right","back","left"}:
                views.setdefault(view,[]).append(filename)
        if views:
            result.append({"directory":Path(directory).relative_to(root).as_posix(),"views":views,"eligible":{"front","right"}<=views.keys() and all(len(v)==1 for v in views.values()),"reviewRequired":True})
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root")
    p.add_argument("--output",required=True)
    a=p.parse_args()
    Path(a.output).write_text(json.dumps(discover(a.root),indent=2),encoding="utf-8")
