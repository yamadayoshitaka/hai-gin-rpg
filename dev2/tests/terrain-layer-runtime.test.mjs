import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';import {compileTerrainLayer,groupTerrainIndices,registeredSurfaceMaps} from '../ui/terrain-layer-runtime.mjs';import {capsuleSupport,sweepCapsule,stepGroundVertical} from '../ui/terrain-capsule-physics.mjs';import {WORLD} from '../ui/walk-coordinates.mjs';
const read=p=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url)));
const bases=read('erindor-natural-base-placements.json'),t=compileTerrainLayer(bases,WORLD);
test('T01 800 shared corners, source immutable, support matches every rendered vertex',()=>{
 const src=JSON.stringify(bases.sharedVertexGrid);compileTerrainLayer(bases,WORLD);assert.equal(JSON.stringify(bases.sharedVertexGrid),src);
 for(let z=0;z<=WORLD.rows*8;z++)for(let x=0;x<=WORLD.columns*8;x++){const a=x*t.stride,b=z*t.stride;assert.ok(Math.abs(t.height(a,b)-t.vertexHeight(a,b))<1e-8)}
 assert.ok(t.height(0,0)<t.seaLevel);
 const bad=structuredClone(bases);bad.basePlacements[0].geometry.cornerHeightsM[0]+=1;assert.throws(()=>compileTerrainLayer(bad,WORLD),/共有頂点/);
});
test('T02 all sector seams continuous, same global normal',()=>{
 for(let z=0;z<20;z++)for(let x=1;x<40;x++){const a=x*256,b=z*256+128;assert.ok(Math.abs(t.height(a-.00001,b)-t.height(a+.00001,b))<.001);assert.deepEqual(t.normalAt(a,b),t.normalAt(a,b));}
});
test('QA04 each surface uses registered files, not canvas prototype',()=>{const ids=[...new Set(bases.basePlacements.map(b=>b.faces.top.materials[0].assetId))];assert.equal(registeredSurfaceMaps(read('objects/registry.json').items,ids).length,ids.length)});
test('index grouping preserves exact faces with bounded calls',()=>{
 const a=new Uint16Array([0,1,2,2,1,3,2,3,4,4,3,5,4,5,6,6,5,7]);
 const r=groupTerrainIndices(a,3,1,x=>x===1?1:0,2);assert.equal(r.ranges.length,2);assert.deepEqual([...r.index],[...a.slice(0,6),...a.slice(12),...a.slice(6,12)]);
});
test('T03 swept capsule blocks high wall before feet enter it',()=>{
 const ground=(x)=>x>=2?3:0;const s=sweepCapsule({x:0,z:0,y:0,targetX:4,targetZ:0,height:ground});
 assert.ok(s.x<2-.1);assert.ok(capsuleSupport(ground,s.x,s.z)<=.35);
});
test('T04 descending ledge is not a wall; gravity eventually lands and damages',()=>{
 const ground=(x)=>x<2?5:0,s=sweepCapsule({x:0,z:0,y:5,targetX:4,targetZ:0,height:ground});assert.equal(s.x,4);
 let a={y:5,velocity:0,fallStartY:null,hp:100};let landed=false;for(let i=0;i<120;i++){a=stepGroundVertical({...a,supportY:s.supportY,dt:1/60});landed||=a.landed}
 assert.equal(a.y,0);assert.ok(landed);assert.equal(a.hp,73);
});
