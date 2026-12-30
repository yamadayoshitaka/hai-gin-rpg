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
const [requestPath,...flags]=process.argv.slice(2);
if(!requestPath||flags.length>2||flags.some(f=>!['--apply','--commit'].includes(f))||new Set(flags).size!==flags.length||(flags.includes('--commit')&&!flags.includes('--apply'))){console.error('Usage: node scripts/dev2-apply-layer3-patch.mjs REQUEST.json [--apply [--commit]]');process.exit(2);}
const apply=flags.includes('--apply'),commit=flags.includes('--commit');
if(requestPath&&resolve(requestPath)===basePath)throw Error('正本JSONを保存要求として指定できません');
const raw=readFileSync(basePath,'utf8'),registryRaw=readFileSync(registryPath,'utf8');
const request=JSON.parse(readFileSync(requestPath,'utf8'));
const before={baseSha256:await sha256Text(raw),registrySha256:await sha256Text(registryRaw)};
const result=applyLayer3Patch(JSON.parse(raw),JSON.parse(registryRaw),request,before);
const next=JSON.stringify(result.bases,null,2)+'\n';
if(apply){
 const git=(...args)=>execFileSync('git',['-C',root,...args],{encoding:'utf8'}).trim();
 if(git('rev-parse','--show-toplevel')!==root.replace(/\/$/, '')||git('branch','--show-current')!=='dev2-objects')throw Error('dev2-objects作業ツリー以外では適用不可');
 if(git('status','--porcelain','--',baseRel,registryRel))throw Error('正本/登録マスタに未コミット変更あり。適用不可');
 // Refuse unrelated tracked changes; a shallow checkout remains supported.
 if(git('status','--porcelain','--untracked-files=no'))throw Error('他の追跡ファイルに未コミット変更あり。正本保存を中止');
 const temporary=basePath+'.'+randomUUID()+'.tmp';
 try{
  writeFileSync(temporary,next,{flag:'wx'});
  if(readFileSync(basePath,'utf8')!==raw||readFileSync(registryPath,'utf8')!==registryRaw||git('branch','--show-current')!=='dev2-objects'||git('status','--porcelain','--untracked-files=no'))throw Error('適用中に元データ/ブランチ/作業ツリーが変更されました');
  renameSync(temporary,basePath);
  if(commit){
   // Stage only the canonical file, never the request or other unrelated assets.
   git('add','--',baseRel);
   const staged=git('diff','--cached','--name-only');
   if(staged!==baseRel)throw Error('正本以外がステージされています。コミットを中止');
   git('-c','user.name=DEV2 Canonical Save','-c','user.email=dev2-save@users.noreply.github.com','commit','-m','DEV2: apply validated layer3 2D save','--',baseRel);
  }
 }finally{try{unlinkSync(temporary)}catch(error){if(error.code!=='ENOENT')throw error;}}
}
console.log(JSON.stringify({mode:commit?'canonical-committed':apply?'working-tree-updated-not-committed':'validation-only',changedBases:result.changedBases,...result.audit,...before,proposedBaseSha256:await sha256Text(next)},null,2));
