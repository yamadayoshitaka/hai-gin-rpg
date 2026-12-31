import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {auditDev2Release,verifyCanonicalRuntimeIndex} from './dev2-release-quality-gate.mjs';

const load=p=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url),'utf8'));
const world=load('dev2/erindor-natural-base-placements.json');
const roads=load('dev2/erindor-stage-road-network.json');
const registry=load('dev2/objects/registry.json');
const current=readFileSync(new URL('../docs/design/DEV2-700-WORK-LEDGER.md',import.meta.url),'utf8');
const fakeLedger=complete=>Array.from({length:35},(_,a)=>Array.from({length:5},(_,b)=>
 'ABCD'.split('').map(k=>'| '+String(a+1).padStart(2,'0')+'-'+String(b+1).padStart(2,'0')+'-'+k+
 ' | gate | '+k+' | '+(complete?'完了':'未監査')+' | proof |').join('\n')).join('\n')).join('\n');
const approved=()=>{
 const ids=new Set();
 for(const b of world.basePlacements){
  ids.add(b.baseDefinitionId);
  for(const face of Object.values(b.faces||{}))for(const m of face.materials||[])ids.add(m.assetId);
  for(const p of b.surfaceObjectPlacements||[])ids.add(p.assetId);
 }
 return {items:[...ids].map(id=>({id,approved:true,photorealApproved:true,placementReady:true}))};
};

test('current unfinished DEV2 release fails closed even with valid 800 sectors and roads',()=>{
 const result=auditDev2Release({ledger:current,world,registry,roads,indexPresent:false});
 assert.equal(result.ready,false);
 assert.equal(result.total,700);
 assert.ok(result.complete>=335&&result.complete<700);
 assert.ok(result.reasons.some(x=>x.startsWith('RELEASE_UNVERIFIED_STEPS:')));
 assert.ok(result.reasons.includes('RELEASE_OPTIMIZATION_INDEX_MISSING'));
 assert.ok(result.reasons.some(x=>x.startsWith('RELEASE_UNAPPROVED_PLACED_ASSET:')));
});

test('only 700 unique evidence rows + registered approved placements + derived index allow premerge',()=>{
 const result=auditDev2Release({ledger:fakeLedger(true),world,registry:approved(),roads,indexPresent:true,indexVerified:true});
 assert.equal(result.ready,true,result.reasons.join('\n'));
 assert.equal(result.complete,700);
 const duplicate=fakeLedger(true).replace('| 01-01-A |','| 01-02-A |');
 const malformed=auditDev2Release({ledger:duplicate,world,registry:approved(),roads,indexPresent:true,indexVerified:true});
 assert.equal(malformed.ready,false);
 assert.ok(malformed.reasons.includes('RELEASE_LEDGER_INCOMPLETE_SCHEMA'));
 const outOfRange=auditDev2Release({ledger:fakeLedger(true).replace('| 01-01-A |','| 36-01-A |'),world,registry:approved(),roads,indexPresent:true,indexVerified:true});
 assert.ok(outOfRange.reasons.includes('RELEASE_LEDGER_INCOMPLETE_SCHEMA'));
});

test('post-deploy SHA must match the exact approved release revision',()=>{
 const sha='a'.repeat(40),l=fakeLedger(true),r=approved();
 assert.equal(auditDev2Release({ledger:l,world,registry:r,roads,indexPresent:true,indexVerified:true,phase:'published',actualPublishedSha:sha,expectedPublishedSha:sha}).ready,true);
 for(const wrong of [null,'b'.repeat(40),sha.slice(0,30)]){
  const out=auditDev2Release({ledger:l,world,registry:r,roads,indexPresent:true,indexVerified:true,phase:'published',actualPublishedSha:wrong,expectedPublishedSha:sha});
  assert.equal(out.ready,false);
  assert.ok(out.reasons.includes('RELEASE_PUBLIC_SHA_UNVERIFIED'));
 }
});
test('world, roads and unapproved assets cannot be silently omitted',()=>{
 const l=fakeLedger(true),r=approved();
 assert.ok(auditDev2Release({ledger:l,world:{basePlacements:[]},registry:r,roads,indexPresent:true,indexVerified:true}).reasons.includes('RELEASE_CANONICAL_SECTORS'));
 assert.ok(auditDev2Release({ledger:l,world,registry:r,roads:{roads:[]},indexPresent:true,indexVerified:true}).reasons.includes('RELEASE_CANONICAL_ROADS'));
 const absent={items:r.items.slice(1)};
 assert.ok(auditDev2Release({ledger:l,world,registry:absent,roads,indexPresent:true,indexVerified:true}).reasons.some(x=>x.startsWith('RELEASE_UNAPPROVED_PLACED_ASSET:')));
});

test('premerge rejects a missing verified index despite a nominally complete ledger',()=>{
 const result=auditDev2Release({ledger:fakeLedger(true),world,registry:approved(),roads,indexPresent:true,indexVerified:false});
 assert.equal(result.ready,false);
 assert.ok(result.reasons.includes('RELEASE_OPTIMIZATION_INDEX_UNVERIFIED'));
});

test('release gate validates actual index data against raw Git blob SHA and 2D source',()=>{
 const worldBytes=readFileSync(new URL('../dev2/erindor-natural-base-placements.json',import.meta.url));
 const index=load('dev2/objects/base-runtime-index.json');
 assert.equal(verifyCanonicalRuntimeIndex({world,registry,index,worldBytes}),true);
 assert.equal(verifyCanonicalRuntimeIndex({world,registry,index:{...index,worldBlobSha:'f'.repeat(40)},worldBytes}),false);
 const altered=structuredClone(index);altered.sectors[0].materialIds.push('UNREGISTERED_SURFACE');
 assert.equal(verifyCanonicalRuntimeIndex({world,registry,index:altered,worldBytes}),false);
 const wrong=Buffer.from(worldBytes);wrong[20]^=1;
 assert.equal(verifyCanonicalRuntimeIndex({world,registry,index,worldBytes:wrong}),false);
});


test('completed ledger entry without evidence is rejected before release',()=>{
 const ledger=fakeLedger(true).replace('| 01-01-A | gate | A | 完了 | proof |','| 01-01-A | gate | A | 完了 |  |');
 const result=auditDev2Release({ledger,world,registry:approved(),roads,indexPresent:true,indexVerified:true});
 assert.equal(result.ready,false);
 assert.ok(result.reasons.includes('RELEASE_COMPLETION_WITHOUT_EVIDENCE:1'));
});

test('placeholder evidence is not an acceptance proof',()=>{
 for(const placeholder of ['-', '—', '未確認', '未検証', 'TODO', 'TBD', 'N/A']){
  const ledger=fakeLedger(true).replace('| 01-01-A | gate | A | 完了 | proof |',`| 01-01-A | gate | A | 完了 | ${placeholder} |`);
  const result=auditDev2Release({ledger,world,registry:approved(),roads,indexPresent:true,indexVerified:true});
  assert.equal(result.ready,false,placeholder);
  assert.ok(result.reasons.includes('RELEASE_COMPLETION_WITHOUT_EVIDENCE:1'),placeholder);
 }
});

// Ten independent release-gate regression scenarios; no production publish.
test("release safety: duplicate sector ID",()=>{
 const w=structuredClone(world);w.basePlacements[1].sectorId=w.basePlacements[0].sectorId;assert.ok(auditDev2Release({ledger:fakeLedger(true),world:w,registry:approved(),roads,indexPresent:true,indexVerified:true}).reasons.includes('RELEASE_CANONICAL_SECTORS'));
});

test("release safety: 799 sectors",()=>{
 const w={...world,basePlacements:world.basePlacements.slice(1)};assert.ok(auditDev2Release({ledger:fakeLedger(true),world:w,registry:approved(),roads,indexPresent:true,indexVerified:true}).reasons.includes('RELEASE_CANONICAL_SECTORS'));
});

test("release safety: 106 roads",()=>{
 const r={...roads,roads:[...roads.roads,roads.roads[0]]};assert.ok(auditDev2Release({ledger:fakeLedger(true),world,registry:approved(),roads:r,indexPresent:true,indexVerified:true}).reasons.includes('RELEASE_CANONICAL_ROADS'));
});

test("release safety: 104 roads",()=>{
 const r={...roads,roads:roads.roads.slice(1)};assert.ok(auditDev2Release({ledger:fakeLedger(true),world,registry:approved(),roads:r,indexPresent:true,indexVerified:true}).reasons.includes('RELEASE_CANONICAL_ROADS'));
});

test("release safety: unapproved placement",()=>{
 const r=approved();r.items[0].approved=false;assert.ok(auditDev2Release({ledger:fakeLedger(true),world,registry:r,roads,indexPresent:true,indexVerified:true}).reasons.some(x=>x.startsWith('RELEASE_UNAPPROVED_PLACED_ASSET:')));
});

test("release safety: unapproved photoreal",()=>{
 const r=approved();r.items[0].photorealApproved=false;assert.ok(auditDev2Release({ledger:fakeLedger(true),world,registry:r,roads,indexPresent:true,indexVerified:true}).reasons.some(x=>x.startsWith('RELEASE_UNAPPROVED_PLACED_ASSET:')));
});

test("release safety: unready placement",()=>{
 const r=approved();r.items[0].placementReady=false;assert.ok(auditDev2Release({ledger:fakeLedger(true),world,registry:r,roads,indexPresent:true,indexVerified:true}).reasons.some(x=>x.startsWith('RELEASE_UNAPPROVED_PLACED_ASSET:')));
});

test("release safety: invalid release phase",()=>{
 assert.ok(auditDev2Release({ledger:fakeLedger(true),world,registry:approved(),roads,indexPresent:true,indexVerified:true,phase:'unknown'}).reasons.includes('RELEASE_INVALID_PHASE'));
});

test("release safety: published SHA mismatch",()=>{
 assert.ok(auditDev2Release({ledger:fakeLedger(true),world,registry:approved(),roads,indexPresent:true,indexVerified:true,phase:'published',expectedPublishedSha:'a'.repeat(40),actualPublishedSha:'b'.repeat(40)}).reasons.includes('RELEASE_PUBLIC_SHA_UNVERIFIED'));
});

test("release safety: incomplete ledger",()=>{
 const ledger=fakeLedger(true).replace('| 01-01-A | gate | A | 完了 | proof |','| 01-01-A | gate | A | 未監査 | proof |');assert.ok(auditDev2Release({ledger,world,registry:approved(),roads,indexPresent:true,indexVerified:true}).reasons.includes('RELEASE_UNVERIFIED_STEPS:699/700'));
});

test('published SHA contract accepts only exact lowercase 40-byte commit identity',()=>{
 const ledger=fakeLedger(true),r=approved(),sha='a'.repeat(40);
 for(const bad of [undefined,null,'',sha.toUpperCase(),sha+'x','0'.repeat(39),'g'.repeat(40)]){
  const out=auditDev2Release({ledger,world,registry:r,roads,indexPresent:true,indexVerified:true,phase:'published',expectedPublishedSha:bad,actualPublishedSha:bad});
  assert.ok(out.reasons.includes('RELEASE_PUBLIC_SHA_UNVERIFIED'),String(bad));
 }
 assert.equal(auditDev2Release({ledger,world,registry:r,roads,indexPresent:true,indexVerified:true,phase:'published',expectedPublishedSha:sha,actualPublishedSha:sha}).ready,true);
});
test('published SHA contract rejects missing actual SHA and mismatched revision',()=>{
 const ledger=fakeLedger(true),r=approved(),sha='b'.repeat(40);
 for(const actual of [null,undefined,'',sha.slice(0,39),'c'.repeat(40)]){
  const out=auditDev2Release({ledger,world,registry:r,roads,indexPresent:true,indexVerified:true,phase:'published',expectedPublishedSha:sha,actualPublishedSha:actual});
  assert.equal(out.ready,false);
  assert.ok(out.reasons.includes('RELEASE_PUBLIC_SHA_UNVERIFIED'));
 }
});

test('duplicate registry IDs cannot override a previously approved placement',()=>{
 const r=approved();r.items.push({...r.items[0],approved:false});
 const out=auditDev2Release({ledger:fakeLedger(true),world,registry:r,roads,indexPresent:true,indexVerified:true});
 assert.ok(out.reasons.includes('RELEASE_DUPLICATE_REGISTRY_ID'));
});
test('duplicate road IDs are rejected even when the count remains 105',()=>{
 const r=structuredClone(roads);r.roads[1].id=r.roads[0].id;
 const out=auditDev2Release({ledger:fakeLedger(true),world,registry:approved(),roads:r,indexPresent:true,indexVerified:true});
 assert.ok(out.reasons.includes('RELEASE_DUPLICATE_ROAD_ID'));
});
test('missing road IDs fail closed',()=>{
 const r=structuredClone(roads);delete r.roads[0].id;
 const out=auditDev2Release({ledger:fakeLedger(true),world,registry:approved(),roads:r,indexPresent:true,indexVerified:true});
 assert.ok(out.reasons.includes('RELEASE_ROAD_ID_MISSING'));
});
