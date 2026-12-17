"""Run the existing Blender head master in an isolated output directory."""
import argparse,json,shutil,subprocess
from pathlib import Path
from PIL import Image,ImageDraw
from head_fit import fit
def main():
    p=argparse.ArgumentParser()
    p.add_argument("target",type=Path);p.add_argument("baseline",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--blender",default="blender")
    p.add_argument("--allow-partial",action="store_true",help="Only accepted measured dimensions; remaining values stay at master defaults; never approve")
    a=p.parse_args()
    master=Path(__file__).resolve().parents[2]/"head-master-v1"
    out=a.output.resolve();out.mkdir(parents=True,exist_ok=False)
    config,audit=fit(json.loads((master/"assembly.json").read_text()),json.loads(a.target.read_text()),json.loads(a.baseline.read_text()))
    (out/"fit_audit.json").write_text(json.dumps(audit,indent=2))
    if not audit["fit_complete"] and not (a.allow_partial and audit["ready"] and audit["parameters"]):raise ValueError("incomplete or rejected dimensions; see fit audit")
    cfg=out/"assembly.json";cfg.write_text(json.dumps(config,indent=2))
    shutil.copytree(master/"reference",out/"reference")
    subprocess.run([a.blender,"-b","-t","4","--python-exit-code","1","-P",str(master/"build.py"),"--",str(cfg),str(out/"generated")],check=True,timeout=3600)
    sheet=Image.new("RGB",(2000,690),"white");draw=ImageDraw.Draw(sheet)
    for i,view in enumerate(("front","right","back","left")):
        with Image.open(out/"generated"/"review"/(view+".png")) as im:
            sheet.paste(im.convert("RGB"),(i*500,40))
        draw.text((i*500+10,12),view,fill="black")
    sheet.save(out/"four_views.jpg",quality=95)
if __name__=="__main__":main()

