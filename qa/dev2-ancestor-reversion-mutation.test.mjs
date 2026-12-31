import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdirSync,mkdtempSync,copyFileSync,symlinkSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join,dirname,resolve} from 'node:path';
import {spawnSync} from 'node:child_process';

const root=resolve(import.meta.dirname,'..');
const policy=JSON.parse(readFileSync(join(root,'dev2/contracts/runtime-safety-v1.json'),'utf8'));
const sourceText=(relative)=>readFileSync(join(root,relative),'utf8');
const check=(cwd)=>spawnSync(process.execPath,['scripts/dev2-regression-lock.mjs'],{cwd,encoding:'utf8',timeout:20000});

test('DEV2 ancestry protection refuses actual forest, rail, water and camera rollbacks',()=>{
 const workspace=mkdtempSync(join(tmpdir(),'dev2-ancestor-guard-'));
 try{
  for(const relative of policy.protectedFiles){
   const target=join(workspace,relative);
   mkdirSync(dirname(target),{recursive:true});
   copyFileSync(join(root,relative),target);
  }
  const model='assets/game/characters/test/commander-female/master.glb';
  const modelTarget=join(workspace,model);
  mkdirSync(dirname(modelTarget),{recursive:true});
  symlinkSync(join(root,model),modelTarget);
  let result=check(workspace);
  assert.equal(result.status,0,result.stderr+'\n'+result.stdout);
  const mutations=[
   {
    label:'remove forest registry',
    path:'dev2/objects/registry.json',
    change:(s)=>{const j=JSON.parse(s);j.items=j.items.filter(i=>i.id!=='ERD_FOREST_TEXTURE_CLUSTER_V1');return JSON.stringify(j)}
   },
   {
    label:'replace 3010 lightweight forest placements with heavy candidates',
    path:'dev2/erindor-natural-base-placements.json',
    change:(s)=>s.replace('"assetId": "ERD_FOREST_TEXTURE_CLUSTER_V1"','"assetId": "NATURE_TREE_VOLUMETRIC_BROADLEAF_CANDIDATE"')
   },
   {
    label:'remove registered guardrail post and crossbar contacts',
    path:'dev2/objects/registry.json',
    change:(s)=>{const j=JSON.parse(s);j.items.find(i=>i.id==='FIELD_GUARDRAIL_HEWN_MODULAR_V2').collisionComponents=[];return JSON.stringify(j)}
   },
   {
    label:'remove swim-tread motion binding',
    path:'dev2/objects/action-master.json',
    change:(s)=>{const j=JSON.parse(s);j.actions=j.actions.filter(a=>a.id!=='swim_tread');return JSON.stringify(j)}
   },
   {
    label:'remove guardrail streaming',
    path:'dev2/erindor-walk-prototype.html',
    change:(s)=>s.replace('function refreshGuardrailStream(force=false)','function refreshGuardrailStreamRemoved(force=false)')
   },
   {
    label:'collapse camera into first-person',
    path:'dev2/erindor-walk-prototype.html',
    change:(s)=>s.replace('cameraDistance=Math.max(8,cameraDistance)','cameraDistance=Math.max(0,cameraDistance)')
   }
  ];
  for(const m of mutations){
   const file=join(workspace,m.path),base=sourceText(m.path),modified=m.change(base);
   assert.notEqual(modified,base,'invalid regression test fixture: '+m.label);
   writeFileSync(file,modified);
   result=check(workspace);
   assert.notEqual(result.status,0,'rollback escaped safety lock: '+m.label);
   assert.match(result.stderr,/DEV2 regression lock rejected/);
   writeFileSync(file,base);
  }
 }finally{
  rmSync(workspace,{recursive:true,force:true});
 }
});
