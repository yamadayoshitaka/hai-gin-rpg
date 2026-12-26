"""Run one or two independent candidate passes; never auto-approve or place.
Example: python run_two_pass_photoreal.py --input /licensed-cc0 --output /tmp/qa --category road --passes 2
"""
import argparse, json, subprocess, sys
from pathlib import Path
from validate_photoreal_pbr import validate
from photo_research_gate import assert_can_generate
def main():
 p=argparse.ArgumentParser()
 p.add_argument('--input',required=True);p.add_argument('--output',required=True)
 p.add_argument('--category',choices=['grassland','road','rock','forestfloor','sand','mud','cobblestone'],required=True)
 p.add_argument('--passes',type=int,choices=[1,2],default=1);p.add_argument('--blender',default='blender')
 a=p.parse_args();src=Path(a.input).resolve();out=Path(a.output).resolve()
 assert_can_generate(a.category,a.passes)
 evidence=validate(src)
 script=Path(__file__).with_name('build_photoreal_terrain_blender.py')
 out.mkdir(parents=True,exist_ok=True)
 for n in range(1,a.passes+1):
  dest=out/('pass-'+str(n));dest.mkdir(exist_ok=True)
  cmd=[a.blender,'-b','--python-exit-code','1','-t','2','--python',str(script),'--',str(src),str(dest),a.category,str(n)]
  subprocess.run(cmd,check=True,timeout=900)
  required=[dest/'candidate.glb',*[dest/(v+'.glb') for v in ('near','mid','far')],*[dest/(v+'.png') for v in ('near','mid','far')],dest/'candidate-review.json']
  if a.category=='forestfloor':required.append(dest/'detail.png')
  if any(not f.is_file() or f.stat().st_size<100 for f in required):raise RuntimeError('MISSING_CANDIDATE_EVIDENCE')
  review=json.loads((dest/'candidate-review.json').read_text())
  if review.get('approved') is not False or review.get('placementAllowed') is not False or sorted(review.get('lod',{}))!=['far','mid','near']:
   raise RuntimeError('UNSAFE_OR_INCOMPLETE_REVIEW_CONTRACT')
 (out/'SUMMARY.json').write_text(json.dumps({'category':a.category,'passes':a.passes,'approved':False,'placementAllowed':False,'photoInput':evidence,'next':'Review real near/mid/far renders; do not auto-approve'},indent=2)+'\n')
 print('TWO_PASS_MAX_CANDIDATE_GENERATION_COMPLETE; NOT_PHOTOREAL_APPROVED')
if __name__=='__main__':main()
