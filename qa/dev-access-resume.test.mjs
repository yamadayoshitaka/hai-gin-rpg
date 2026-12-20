import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {bakeBuildings,buildingCollision,buildingBlocked,createBuildingDoorRegistry,liftCabinPose,liftCabinFloor,liftShaftEntryBlocked,applyDoorGeometry} from '../src/product-game/map-studio-buildings.mjs';
import {prepareRemainingAccess,verifyAccessDoors} from '../scripts/dev-repair/remaining-access-data.mjs';
const master=JSON.parse(fs.readFileSync('data/map-studio/objects.json'));
const bake=(id,placement='test')=>bakeBuildings({buildings:[{id:placement,objectId:id,position:[0,0,0],yaw:0,scale:1}]},master);
test('compiled royal lift, not a synthetic fixture: floor and sliding door move together; generic swing registry excludes it',()=>{
 const b=bake('arch-assembly-royal-castle','castle'),base=buildingCollision(b),start=liftCabinFloor(base,'castle');
 assert.ok(start?.path.includes('arch-assembly-royal-castle/lift-cabin/p0'));
 assert.equal(start.max[1],.5);assert.equal(createBuildingDoorRegistry(b).filter(d=>d.id.includes('lift-cabin')).length,0);
 const closed=liftCabinPose(b,'castle',5,false),open=liftCabinPose(b,'castle',5,true);
 assert.ok(closed&&open);assert.equal(liftCabinFloor(open.collision,'castle').max[1],5.5);
 assert.equal(liftShaftEntryBlocked(base,open.collision,'castle',6,-25,.5,.5),true);
 assert.equal(liftShaftEntryBlocked(base,open.collision,'castle',6,-25,5.5,5.5),false);
 const path='castle/arch-assembly-royal-castle/lift-cabin/cabin-door/part-0';
 assert.ok(closed.collision.some(p=>p.path===path)&&open.collision.some(p=>p.path===path));
 assert.ok(open.collision.find(p=>p.path===path).min[0]>closed.collision.find(p=>p.path===path).min[0]);
});
test('accepted door pose updates canonical collider references; old closed collider cannot reappear after intact filter',()=>{
 const b=bake('arch-assembly-door'),original=buildingCollision(b),live=original.filter(()=>true),[door]=createBuildingDoorRegistry(b);
 assert.ok(door);const old=original[0];assert.equal(buildingBlocked(live,0,0,0,.28,1.75),true);
 const closed=door.state.pose();const paths=closed.groups.flat().map(l=>l.path);
 class Matrix4{fromArray(a){this.elements=a;return this;}}
 const mesh={isInstancedMesh:true,userData:{paths},instanceMatrix:{},setMatrixAt(){}};
 const root={traverse(fn){fn(mesh);}};
 door.state.toggle();
 for(let i=0;i<20;i++)door.state.tick(.1,[],pose=>applyDoorGeometry({Matrix4},root,pose,live));
 assert.equal(original[0],old);assert.equal(buildingBlocked(original.filter(()=>true),0,0,0,.28,1.75),false);
 door.state.toggle();
 for(let i=0;i<20;i++)door.state.tick(.1,[{x:0,z:0,feet:0,radius:.28,height:1.75}],pose=>applyDoorGeometry({Matrix4},root,pose,live));
 assert.ok(door.state.blocked);assert.notEqual(door.state.angle,0);
});
test('garden explicit changes and five missing entrances are real compiled leaves and open-path safe; rerun is idempotent',()=>{
 const candidate=structuredClone(master);prepareRemainingAccess(candidate);verifyAccessDoors(candidate);
 assert.deepEqual(prepareRemainingAccess(candidate),[]);
});
test('official DEV menu retains 2D editors and production masters without direct world shortcuts',()=>{
 const menu=fs.readFileSync('map-development-menu.html','utf8'),map=fs.readFileSync('eryndor-map.html','utf8');
 assert.deepEqual([...menu.matchAll(/href="([^"]+)"/g)].map(m=>m[1]),['./eryndor-map.html','./map-studio.html?capital=celestia-capital','./map-studio.html?eryndor=275,209','./object-catalog.html','./building-studio.html','./audio-asset-viewer.html','./tools/universal-model-studio-v1/index.html']);
 const editor=fs.readFileSync('map-studio.html','utf8'),catalog=fs.readFileSync('object-catalog.html','utf8');
 assert.ok(editor.includes('./object-catalog.html?pick=1')&&editor.includes('sr:tile-pick')&&catalog.includes('sr:tile-pick'));
 assert.ok(!map.includes('>テストマップ</a>'));
 assert.ok(map.includes('id="editArea"')&&map.includes('id="enter"'));
 assert.ok(map.includes('map-studio.html?capital=celestia-capital')&&map.includes('map-studio.html?eryndor='));
});
test('fountain water is tied to compiled basin, bounded, nearby-only and stops when destroyed',async()=>{
 const {collectFountainSources,writeFountainParticles}=await import('../src/product-game/fountain-flow.mjs');
 const b=bake('arch-assembly-fountain'),sources=collectFountainSources(b);
 assert.equal(sources.length,1);const s=sources[0];assert.ok(s.y>s.base&&s.radius>0);
 const out=new Float32Array(4*64*3);
 assert.equal(writeFountainParticles(out,sources,0,0,.5),64);
 assert.ok(out.slice(0,64*3).every(Number.isFinite));
 assert.equal(writeFountainParticles(out,sources,100,100,.5),0);
 assert.equal(writeFountainParticles(out,sources,0,0,.5,{hidden:new Set([s.path])}),0);
 assert.equal(writeFountainParticles(out,Array(30).fill(s),0,0,.5),256);
});
test('walking and traversal share the absent lift entry guard; floor selection uses compiled floor metadata',()=>{
 const runtime=fs.readFileSync('map-studio.html','utf8');
 assert.match(runtime,/function liftEntryForbidden\(a,b,feet\)/);
 assert.match(runtime,/if\(liftEntryForbidden\(a,b,feet\)\)return false/);
 assert.match(runtime,/const blocked=\(px,py,pz\)=>liftEntryForbidden\(px\/size,pz\/size,airY\)/);
 assert.doesNotMatch(runtime,/f\.id==='lift-1'|l\.path\.startsWith\('lift-cabin\/'\)/);
});


import './field-mobile-controls.test.mjs';

import './royal-lift-relocation.test.mjs';

import './residential-access.test.mjs';
