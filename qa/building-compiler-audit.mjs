import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {compileBuilding,point} from '../src/building-compiler.mjs';
const data=JSON.parse(readFileSync(new URL('../data/map-studio/objects.json',import.meta.url)));
for(const o of data.objects.filter(o=>o.model.type==='building-assembly')){
 const c=compileBuilding(data,o.id);assert.ok(c.leaves.length>0);const expected=new Set(c.leaves.map(p=>p.shape+'|'+p.material)).size;assert.equal(c.groups.length,expected,o.id+' grouping');assert.equal(c.groups.flat().length,c.leaves.length,o.id+' part preservation');assert.ok(c.groups.length<=c.leaves.length);assert.ok(c.bounds.max.every((v,i)=>v>c.bounds.min[i]));console.log(o.id,c.stats,c.bounds);
}
const bridge=compileBuilding(data,'arch-assembly-bridge');
assert.deepEqual(bridge.anchors[0].position,[-10,3.6,0]);assert.ok(bridge.leaves.find(p=>p.path.endsWith('/deck')).collision.walkable);
const castle=compileBuilding(data,'arch-assembly-castle');assert.ok(castle.leaves.some(p=>p.path.includes('/tower00/body')));
const bad=structuredClone(data),o=bad.objects.find(o=>o.id==='arch-assembly-bridge');o.design.parts[0].objectId=o.id;assert.throws(()=>compileBuilding(bad,o.id),/cycle/);o.design.parts[0].objectId='nope';assert.throws(()=>compileBuilding(bad,o.id),/Missing object/);
const moved=structuredClone(data),p=moved.objects.find(o=>o.id==='arch-assembly-bridge').design.parts[0];p.rotation=[0,90,0];p.position=[2,3,4];p.scale=[2,1,1];const leaf=compileBuilding(moved,'arch-assembly-bridge').leaves[0];assert.deepEqual(point(leaf.matrix,[0,0,0]),[2,3,4]);assert.ok(Math.abs(point(leaf.matrix,[.5,0,0])[2]-3)<1e-6);
console.log('Building compiler audit passed');

import {bakeBuildings,buildingCollision,buildingGround,buildingBlocked} from '../src/map-studio-buildings.mjs';
const placements=[{id:'a',objectId:'arch-assembly-bridge',position:[20,0,30],yaw:0,scale:1},{id:'b',objectId:'arch-assembly-bridge',position:[100,2,30],yaw:Math.PI/2,scale:2}];
const baked=bakeBuildings({buildings:placements},data),restored=JSON.parse(JSON.stringify(baked));
assert.equal(Object.keys(restored.definitions).length,1);assert.deepEqual(restored.placements,placements);
assert.deepEqual(buildingCollision(restored),buildingCollision(baked));
const parts=buildingCollision(restored),deck=parts.find(p=>p.path.startsWith('a/')&&p.path.endsWith('/deck'));assert.ok(deck?.walkable);
const x=(deck.min[0]+deck.max[0])/2,z=(deck.min[2]+deck.max[2])/2,y=deck.max[1];
assert.equal(buildingGround(parts,x,z,0,y),y);assert.equal(buildingGround(parts,x,z,0,y-1),0);
assert.equal(buildingBlocked(parts,-100,-100,0,.3,1.7),false);
assert.throws(()=>bakeBuildings({buildings:[placements[0],placements[0]]},data),/Invalid building placement/);
console.log('Building placement serialization and collision audit passed');

import {prepareNearDefinitionBuckets,prewarmNearDefinitionBuckets} from '../src/map-studio-buildings.mjs';
const id='arch-assembly-bridge';
const legacy=structuredClone(restored);delete legacy.nearBucketIndex;
const expectedBuckets=prepareNearDefinitionBuckets(legacy,id);
assert.deepEqual(prepareNearDefinitionBuckets(restored,id),expectedBuckets);
assert.equal(prepareNearDefinitionBuckets(restored,id),prepareNearDefinitionBuckets(restored,id));
for(const mutate of [
 p=>{p.nearBucketIndex.version=999},
 p=>{p.nearBucketIndex.definitions[id][0][0]='invalid-key'},
 p=>{p.nearBucketIndex.definitions[id][0][1].push(-1)},
 p=>{p.nearBucketIndex.definitions[id][0][1].push(p.nearBucketIndex.definitions[id][0][1][0])},
 p=>{p.nearBucketIndex.definitions[id].pop()}
]){
 const copy=structuredClone(restored);mutate(copy);assert.deepEqual(prepareNearDefinitionBuckets(copy,id),expectedBuckets);
}
assert.equal(await prewarmNearDefinitionBuckets(restored,{yieldTurn:async()=>{}}),1);
assert.equal(await prewarmNearDefinitionBuckets(restored,{yieldTurn:async()=>{},isCurrent:()=>false}),0);
console.log('Building bucket persistence and fallback audit passed');
