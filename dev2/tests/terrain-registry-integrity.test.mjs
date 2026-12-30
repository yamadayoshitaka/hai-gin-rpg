import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
const root=new URL('../',import.meta.url);
const bases=JSON.parse(readFileSync(new URL('erindor-natural-base-placements.json',root),'utf8'));
const registry=JSON.parse(readFileSync(new URL('objects/registry.json',root),'utf8'));
const byId=new Map(registry.items.map(x=>[x.id,x]));
test('every layer-3 placement resolves to a registered and existing GLB',()=>{
 let count=0;
 for(const base of bases.basePlacements)for(const p of base.surfaceObjectPlacements||[]){
  const item=byId.get(p.assetId);
  assert.ok(item,'unregistered '+p.assetId+' at '+base.sectorId);
  assert.ok(item.temporaryApproval||item.approved,'not approved '+p.assetId);
  assert.ok(item.placementReady,'not placement-ready '+p.assetId);
  if(item.assetType==='procedural_foliage_cluster'){
   assert.ok(/^crossed_alpha_(foliage|grass|flower|shrub)_instanced_v1$/.test(item.renderProfile),'unregistered foliage renderer '+p.assetId);
   assert.ok(item.active===true,'inactive foliage master '+p.assetId);
  }else{
   assert.ok(item.candidateModel,'no GLB path '+p.assetId);
   assert.ok(!item.candidateModel.includes('..'),'unsafe GLB path '+p.assetId);
   assert.ok(existsSync(new URL('objects/'+item.candidateModel,root)),'missing GLB '+p.assetId);
  }
  count++;
 }
 assert.ok(count>0,'expected registered forest placements');
});
test('no unregistered procedural tree fallback in walk viewer',()=>{
 const html=readFileSync(new URL('erindor-walk-prototype.html',root),'utf8');
 assert.ok(!html.includes('new THREE.ConeGeometry(1,1,7)'));
 assert.ok(!html.includes('ERD_FOREST_TREE_PROTOTYPE'));
 assert.ok(html.includes("fetch('./objects/registry.json'"));
});
