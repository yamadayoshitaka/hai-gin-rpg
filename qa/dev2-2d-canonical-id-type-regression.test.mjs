import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {assertCanonical} from '../dev2/objects/base-save-transaction.mjs';
const read=p=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url),'utf8'));
const source=()=>[
 read('dev2/erindor-natural-base-placements.json'),
 read('dev2/objects/registry.json'),
 read('dev2/erindor-800-sectors.json'),
 read('dev2/erindor-stage-road-network.json')
];
test('2D canonical source remains valid under strict identifier validation',()=>{
 assert.doesNotThrow(()=>assertCanonical(...source()));
});
test('2D save rejects numeric registered asset IDs',()=>{
 const [world,registry,sectors,roads]=source();
 registry.items[0].id=12345;
 assert.throws(()=>assertCanonical(world,registry,sectors,roads),/登録ID不正/);
});
test('2D save rejects non-string base and placement IDs',()=>{
 const [world,registry,sectors,roads]=source();
 world.basePlacements[0].basePlacementId=123;
 assert.throws(()=>assertCanonical(world,registry,sectors,roads),/区画ID不一致/);
 const [w,r,s,rd]=source();
 const populated=w.basePlacements.find(b=>b.surfaceObjectPlacements?.length);
 assert.ok(populated,'canonical fixture must contain at least one third-layer placement');
 populated.surfaceObjectPlacements[0].placementId=123;
 assert.throws(()=>assertCanonical(w,r,s,rd),/第3層ID不正/);
});
