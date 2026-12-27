#!/usr/bin/env python3
"""Connect only verified GLB binaries from the seven-lane build to temporary catalog."""
import argparse,json,pathlib,shutil,struct
p=argparse.ArgumentParser()
p.add_argument('--artifacts',required=True)
p.add_argument('--run-id',type=int,required=True)
a=p.parse_args()
root=pathlib.Path(__file__).resolve().parent
catalog_path=root/'phase1-temporary-catalog.json'
catalog=json.loads(catalog_path.read_text())
backlog=json.loads((root/'phase1-v2-redesign-backlog.json').read_text())['candidates']
by_source={e['id']:e for e in catalog['entries']}
assert len(backlog)==len(by_source)==66
out=root/'temporary-glb'
src=pathlib.Path(a.artifacts)
expected=set()
for item in backlog:
 entry=by_source[item['sourceCandidateId']]
 assert entry['lane']==item['lane']
 models={}
 for lod in ('near','mid','far'):
  filename=item['proposedCandidateId']+'_'+lod+'.glb'
  source=src/('dev2-phase1-198-temporary-'+item['lane'])/filename
  if not source.is_file():
   raise FileNotFoundError(source)
  data=source.read_bytes()
  if len(data)<1024 or data[:4]!=b'glTF' or struct.unpack_from('<I',data,8)[0]!=len(data):
   raise ValueError('Invalid GLB: '+str(source))
  destination=out/filename
  destination.parent.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(source,destination)
  models[lod]='map-tiles/temporary-glb/'+filename
  expected.add(filename)
 entry['lodModels']=models
 entry['activeModel']=models['near']
 entry['modelAvailability']='verified'
 entry['placementReady']=True
 entry['previewOnly']=False
 entry['temporaryApproval']=True
 entry['photorealApproved']=False
assert len(expected)==198
catalog['sourceRunId']=a.run_id
catalog_path.write_text(json.dumps(catalog,ensure_ascii=False,indent=2)+'\n')
print('CONNECTED',len(by_source),'assets',len(expected),'GLBs')
