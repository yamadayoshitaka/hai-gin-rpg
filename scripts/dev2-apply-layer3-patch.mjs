#!/usr/bin/env node
import {readFileSync,writeFileSync,renameSync,unlinkSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import {resolve} from 'node:path';
import {execFileSync} from 'node:child_process';
import {randomUUID} from 'node:crypto';
import {applyLayer3Patch,sha256Text} from '../dev2/objects/map-tiles/common-terrain-base/layer3-save-transaction.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const baseRel='dev2/erindor-natural-base-placements.json',registryRel='dev2/objects/registry.json';
const basePath=resolve(root,baseRel),registryPath=resolve(root,registryRel);
const [requestPath,flag,...extra]=process.argv.slice(2);
if(!requestPath||extra.length||(flag&&flag!=='--apply')){console.error('Usage: node scripts/dev2-apply-layer3-patch.mjs REQUEST.json [--apply]');process.exit(2);}
const apply=flag==='--apply';
const raw=readFileSync(basePath,'utf8'),registryRaw=readFileSync(registryPath,'utf8');
const request=JSON.parse(readFileSync(requestPath,'utf8'));
const before={baseSha256:await sha256Text(raw),registrySha256:await sha256Text(registryRaw)};
const result=applyLayer3Patch(JSON.parse(raw),JSON.parse(registryRaw),request,before);
const next=JSON.stringify(result.bases,null,2)+'\n';
if(apply){
 const git=(...args)=>execFileSync('git',['-C',root,...args],{encoding:'utf8'}).trim();
 if(git('rev-parse','--show-toplevel')!==root.replace(/\/$/, '')||git('branch','--show-current')!=='dev2-objects')throw Error('dev2-objects作業ツリー以外では適用不可');
 if(git('status','--porcelain','--',baseRel,registryRel))throw Error('正本/登録マスタに未コミット変更あり。適用不可');
 // A save must not be applied over a detached or diverged working tree.
 if(git('rev-parse','--is-shallow-repository')==='true')throw Error('shallow checkoutでは正本保存不可');
 if(git('status','--porcelain','--untracked-files=no').split('\n').some(line=>line&& !line.endsWith(' '+baseRel)&&!line.endsWith(' '+registryRel)))throw Error('他の追跡ファイルに未コミット変更あり。正本保存を中止');
 const temporary=basePath+'.'+randomUUID()+'.tmp';
 try{
  writeFileSync(temporary,next,{flag:'wx'});
  if(readFileSync(basePath,'utf8')!==raw||readFileSync(registryPath,'utf8')!==registryRaw||git('branch','--show-current')!=='dev2-objects')throw Error('適用中に元データ/ブランチが変更されました');
  renameSync(temporary,basePath);
 }finally{try{unlinkSync(temporary)}catch(error){if(error.code!=='ENOENT')throw error;}}
}
console.log(JSON.stringify({mode:apply?'working-tree-updated-not-committed':'validation-only',changedBases:result.changedBases,...result.audit,...before,proposedBaseSha256:await sha256Text(next)},null,2));
