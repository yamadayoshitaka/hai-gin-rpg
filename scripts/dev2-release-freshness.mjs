#!/usr/bin/env node
// Disallow stale DEV2 deployment without penalizing unrelated docs-only commits.
import {execFileSync} from 'node:child_process';
const releaseCommit=process.env.GITHUB_SHA;
const sh=(command,args)=>execFileSync(command,args,{encoding:'utf8'}).trim();
try{
 if(!/^[0-9a-f]{40}$/.test(releaseCommit||''))throw Error('GITHUB_SHA must identify immutable source revision');
 const latest=sh('git',['ls-remote','origin','refs/heads/dev2']).split(/\s+/)[0];
 if(!/^[0-9a-f]{40}$/.test(latest))throw Error('Cannot verify current dev2 branch HEAD');
 if(latest!==releaseCommit){
  sh('git',['fetch','--depth=1','origin','dev2']);
  const protectedSelectors=[
   'dev2/',
   'src/dev2/',
   'data/map-studio/objects.json',
   'qa/dev2-*.test.mjs',
   'scripts/dev2-regression-lock.mjs',
   'scripts/dev2-release-freshness.mjs',
   '.github/workflows/dev2-branch-publish.yml',
   '.github/workflows/dev2-integrate.yml',
   '.github/workflows/dev2-object-master.yml'
  ];
  const changed=sh('git',['diff','--name-only',releaseCommit,'FETCH_HEAD','--',...protectedSelectors]);
  if(changed)throw Error('Newer DEV2 code/contract exists; stale release rejected. Changed: '+changed.split('\n').slice(0,15).join(', '));
  console.log('DEV2 freshness PASS: HEAD advanced only in unrelated documentation/metadata; runtime sources identical.');
 }else{
  console.log('DEV2 freshness PASS: deploying current branch commit '+releaseCommit);
 }
}catch(error){
 console.error('::error::DEV2 stale deployment blocked: '+(error?.message||error));
 process.exitCode=1;
}
