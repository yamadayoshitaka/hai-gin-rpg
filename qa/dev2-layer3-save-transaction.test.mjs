import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,writeFileSync,mkdtempSync,mkdirSync,copyFileSync,rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {dirname,resolve} from 'node:path';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {LAYER3_PATCH_SCHEMA,applyLayer3Patch,editableTopAssets,sha256Text} from '../dev2/objects/map-tiles/common-terrain-base/layer3-save-transaction.mjs';
const root=fileURLToPath(new URL('../',import.meta.url));
const basePath='dev2/erindor-natural-base-placements.json',registryPath='dev2/objects/registry.json';
const raw=readFileSync(resolve(root,basePath),'utf8'),registryRaw=readFileSync(resolve(root,registryPath),'utf8');
const bases=JSON.parse(raw),registry=JSON.parse(registryRaw),hashes={baseSha256:await sha256Text(raw),registrySha256:await sha256Text(registryRaw)};
const eligible=editableTopAssets(bases,registry);
const base=bases.basePlacements.find(b=>b.surfaceObjectPlacements.some(s=>Number.isFinite(s.x)));
const original=base.surfaceObjectPlacements.find(s=>Number.isFinite(s.x)),[sx,sz]=base.geometry.gridIndex,[w,h]=base.geometry.sizeM;
const id='TEST-'+base.basePlacementId+'-unique',target={basePlacementId:base.basePlacementId,placementId:id},pos={x:sx*w+100,z:sz*h+100};
const add={type:'add',...target,assetId:eligible[0].id,...pos};
const request=(...operations)=>({schema:LAYER3_PATCH_SCHEMA,...hashes,operations});
const run=(...operations)=>applyLayer3Patch(bases,registry,request(...operations),hashes);
const selected=result=>result.bases.basePlacements.find(b=>b.basePlacementId===base.basePlacementId);
test('actual 800 bases: add one provisional object and preserve all other data',()=>{
 const result=run(add),after=selected(result);assert.equal(result.audit.bases,800);
 assert.equal(result.audit.layer3Placements,bases.basePlacements.reduce((n,b)=>n+b.surfaceObjectPlacements.length,0)+1);
 assert.equal(after.surfaceObjectPlacements.at(-1).placementId,id);
 assert.equal(after.surfaceObjectPlacements.at(-1).approval,'provisional');
 assert.equal(after.geometry,base.geometry);assert.equal(after.faces,base.faces);assert.equal(after.layerStack,base.layerStack);
 for(const b of bases.basePlacements.filter(b=>b!==base))assert.equal(result.bases.basePlacements.find(x=>x.basePlacementId===b.basePlacementId),b);
 assert.equal(JSON.stringify(bases),JSON.stringify(JSON.parse(raw)));
});
test('actual: move preserves permanent ID and every non-coordinate field',()=>{
 const move={type:'move',basePlacementId:base.basePlacementId,placementId:original.placementId,...pos};
 const after=selected(run(move)).surfaceObjectPlacements.find(s=>s.placementId===original.placementId);
 assert.deepEqual(after,{...original,...pos});
});
test('actual: delete selected definition only; add/move/delete remains transactional',()=>{
 const after=selected(run({type:'delete',basePlacementId:base.basePlacementId,placementId:original.placementId}));
 assert.deepEqual(after.surfaceObjectPlacements,base.surfaceObjectPlacements.filter(s=>s!==original));
 const result=run(add,{type:'move',...target,x:pos.x+10,z:pos.z},{type:'delete',...target});
 assert.deepEqual(result.bases,bases);
});
test('actual: stale base and stale registry revisions are rejected',()=>{
 for(const k of ['baseSha256','registrySha256'])assert.throws(()=>applyLayer3Patch(bases,registry,{...request(add),[k]:'0'.repeat(64)},hashes),/変更/);
});
test('actual: unregistered, non-object, unready, wrong base, and duplicate placement rejected',()=>{
 for(const assetId of ['unknown', 'DEV2_SURFACE_ROAD_GRAVEL_V1','FIELD_GUARDRAIL_001'])assert.throws(()=>run({...add,assetId}));
 assert.throws(()=>run({...add,basePlacementId:'unknown'}));assert.throws(()=>run(add,add));
});
test('actual: invalid coordinates, extra fields, unauthorized updates rejected without mutation',()=>{
 for(const op of [{...add,x:sx*w},{...add,z:NaN},{...add,approval:'formal'},{...add,geometry:{}},{...add,type:'replace'}])assert.throws(()=>run(op));
 assert.equal(JSON.stringify(bases),JSON.stringify(JSON.parse(raw)));
});
test('actual: region vegetation cannot be moved as a point',()=>{
 const b=bases.basePlacements.find(b=>b.surfaceObjectPlacements.some(s=>s.placementRegionUV)),s=b.surfaceObjectPlacements.find(s=>s.placementRegionUV);
 assert.throws(()=>run({type:'move',basePlacementId:b.basePlacementId,placementId:s.placementId,x:b.geometry.gridIndex[0]*256+100,z:b.geometry.gridIndex[1]*256+100}),/移動不可/);
});
test('CLI: dry run does not write; real atomic apply only on clean dev2-objects in isolated clone',()=>{
 const dir=mkdtempSync(resolve(tmpdir(),'dev2-save-test-'));
 const paths=[basePath,registryPath,'dev2/objects/map-tiles/common-terrain-base/layer3-save-transaction.mjs','dev2/objects/map-tiles/common-terrain-base/layer-placement-contract.mjs','dev2/objects/map-tiles/layer3-placement-gate.mjs','scripts/dev2-apply-layer3-patch.mjs'];
 try{
  for(const p of paths){mkdirSync(dirname(resolve(dir,p)),{recursive:true});copyFileSync(resolve(root,p),resolve(dir,p));}
  const git=(...args)=>execFileSync('git',['-C',dir,...args],{encoding:'utf8',stdio:['ignore','pipe','pipe']});
  git('init','-b','dev2-objects');git('add','.');git('-c','user.name=Regression','-c','user.email=regression@example.invalid','commit','-m','Isolated fixture');
  const patch=resolve(dir,'request.json');writeFileSync(patch,JSON.stringify(request(add)));
  const cli=(...args)=>JSON.parse(execFileSync(process.execPath,[resolve(dir,paths.at(-1)),patch,...args],{encoding:'utf8',stdio:['ignore','pipe','pipe']}));
  assert.equal(cli().mode,'validation-only');assert.equal(readFileSync(resolve(dir,basePath),'utf8'),raw);
  git('switch','-c','wrong-branch');assert.throws(()=>cli('--apply'));git('switch','dev2-objects');
  const unrelated=resolve(dir,'scripts/dev2-apply-layer3-patch.mjs');
  const originalScript=readFileSync(unrelated,'utf8');writeFileSync(unrelated,originalScript+'\n// dirty tracked fixture\n');
  assert.throws(()=>cli('--apply'),/他の追跡ファイル/);
  assert.equal(readFileSync(resolve(dir,basePath),'utf8'),raw);
  writeFileSync(unrelated,originalScript);
  writeFileSync(unrelated,originalScript+'\n// staged tracked fixture\n');git('add','scripts/dev2-apply-layer3-patch.mjs');
  assert.throws(()=>cli('--apply'),/他の追跡ファイル/);
  assert.equal(readFileSync(resolve(dir,basePath),'utf8'),raw);
  git('reset','--hard','HEAD');
  const result=cli('--apply');assert.equal(result.mode,'working-tree-updated-not-committed');assert.equal(result.changedBases,1);
  const changed=JSON.parse(readFileSync(resolve(dir,basePath),'utf8'));assert.deepEqual(changed,run(add).bases);
  assert.equal(readFileSync(resolve(dir,registryPath),'utf8'),registryRaw);assert.match(git('status','--porcelain','--',basePath),/M/);assert.throws(()=>cli('--apply'));
 }finally{rmSync(dir,{recursive:true,force:true});}
});

test('actual: deleted permanent ID cannot be resurrected in one save request',()=>{
 const del={type:'delete',basePlacementId:base.basePlacementId,placementId:original.placementId};
 assert.throws(()=>run(del,{...add,placementId:original.placementId}),/削除済み配置ID/);
 assert.throws(()=>run(add,{type:'delete',...target},add),/削除済み配置ID/);
});

test('CLI: explicit --commit saves only canonical base in isolated dev2-objects checkout',()=>{
 const dir=mkdtempSync(resolve(tmpdir(),'dev2-save-commit-test-'));
 const paths=[basePath,registryPath,'dev2/objects/map-tiles/common-terrain-base/layer3-save-transaction.mjs','dev2/objects/map-tiles/common-terrain-base/layer-placement-contract.mjs','dev2/objects/map-tiles/layer3-placement-gate.mjs','scripts/dev2-apply-layer3-patch.mjs'];
 try{
  for(const p of paths){mkdirSync(dirname(resolve(dir,p)),{recursive:true});copyFileSync(resolve(root,p),resolve(dir,p));}
  const git=(...args)=>execFileSync('git',['-C',dir,...args],{encoding:'utf8'}).trim();
  git('init','-b','dev2-objects');git('add','.');git('-c','user.name=Regression','-c','user.email=regression@example.invalid','commit','-m','Fixture');
  const before=git('rev-parse','HEAD'),patch=resolve(dir,'request.json');writeFileSync(patch,JSON.stringify(request(add)));
  const cli=(...args)=>execFileSync(process.execPath,[resolve(dir,paths.at(-1)),patch,...args],{encoding:'utf8'});
  assert.throws(()=>cli('--commit'));
  const result=JSON.parse(cli('--apply','--commit'));
  assert.equal(result.mode,'canonical-committed');assert.notEqual(git('rev-parse','HEAD'),before);
  assert.equal(git('show','--pretty=format:','--name-only','HEAD'),basePath);
  assert.deepEqual(JSON.parse(readFileSync(resolve(dir,basePath),'utf8')),run(add).bases);
  assert.equal(readFileSync(resolve(dir,registryPath),'utf8'),registryRaw);
  assert.equal(git('status','--porcelain','--untracked-files=no'),'');
 }finally{rmSync(dir,{recursive:true,force:true});}
});
