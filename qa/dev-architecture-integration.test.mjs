import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {compileBuilding} from '../src/building-compiler.mjs';
import {resizedAssembly,reconstructFacade} from '../src/architecture-reconstruction.mjs';
import {prepareObjectRegistry} from '../src/object-registration-optimization.mjs';
import {capitalRegion,capitalStageAt,CAPITAL_STAGE_IDS} from '../src/capital-stage-layout.mjs';
import {worldBuildingLights,selectBuildingLights,sceneLightProfile} from '../src/architecture-lighting.mjs';
import {planLocalRoute} from '../src/architecture-navigation.mjs';
import {prepareFieldItem} from '../src/field-items.mjs';
import {updateEnemyAlert} from '../src/world-area-enemy-preview.mjs';
import {bakeBuildings,buildingCollision,buildingGround} from '../src/map-studio-buildings.mjs';
import {createFieldDestruction} from '../src/world-field-destruction.mjs';
const m=JSON.parse(fs.readFileSync('data/map-studio/objects.json')),id='arch-assembly-royal-castle',c=compileBuilding(m,id);
test('reference-derived candidate, original interior, stairs and lights',()=>{
 const spec=JSON.parse(fs.readFileSync('data/map-studio/architecture-references.json'));
 assert.ok(reconstructFacade(spec).length>50);assert.ok(c.leaves.length>4700);assert.ok(c.lights.length>=42);assert.ok(c.mapFeatures.filter(f=>f.type==='room').length>=24);assert.equal(c.mapFeatures.filter(f=>f.id.includes('/ref-stair-')).length,6);
 assert.ok(c.stats.drawCallsAfter<c.stats.drawCallsBefore);
});
test('all registered building definitions and optimization policy compile',()=>{
 const registry=prepareObjectRegistry(m);assert.equal(Object.keys(registry.records).length,m.objects.length);
 for(const suffix of ['house','house-garden','church','dam','bridge','tower','clock-tower','guardrail-wood','guardrail-stone','capital-iron-fence'])
 assert.ok(registry.definitions['arch-assembly-'+suffix].leaves.length);
});
test('resizing a castle keeps original and scales geometry/fixtures',()=>{
 const d=m.objects.find(o=>o.id===id).dimensions,variant=resizedAssembly(m,id,'qa-size',{width:d.width*1.25,height:d.height*.8,depth:d.depth*1.1}),n=compileBuilding({...m,objects:[...m.objects,variant]},variant.id);
 assert.equal(n.leaves.length,c.leaves.length);assert.ok(Math.abs(n.bounds.max[0]-c.bounds.max[0]*1.25)<.01);assert.ok(Math.abs(n.lights[0].position[1]-c.lights[0].position[1]*.8)<.01);
 assert.ok(!m.objects.some(o=>o.id===variant.id));
});
test('capital stage windows stable IDs, no duplicates, consistent overlap',()=>{
 const stage=JSON.parse(fs.readFileSync('data/map-studio/chapter-01-eryndor-capital-stage.json'));const a=capitalRegion(stage,56,56),b=capitalRegion(stage,68,56);
 assert.equal(CAPITAL_STAGE_IDS.length,6);assert.equal(capitalStageAt(280,280),'castle');assert.equal(capitalStageAt(280,530),'field');
 const aIds=new Set(a.buildings.map(p=>p.id));assert.equal(aIds.size,a.buildings.length);
 const common=b.buildings.filter(p=>aIds.has(p.id));assert.ok(common.length>0);
 for(const p of common){const q=a.buildings.find(o=>o.id===p.id);assert.equal(q.position[0]+a.continentOrigin[0],p.position[0]+b.continentOrigin[0]);}
 assert.ok(a.heights.length===(a.width+1)*(a.height+1));for(const p of [...a.buildings,...a.scenery.buildings])assert.ok(m.objects.some(o=>o.id===p.objectId),p.objectId);
});
test('lighting transforms, budget, darkness, line-of-sight',()=>{
 const b=bakeBuildings({buildings:[{id:'r',objectId:id,position:[1,12,2],yaw:0,scale:1}]},m),lights=worldBuildingLights(b);
 assert.equal(lights.length,c.lights.length);assert.equal(lights[0].position[1],c.lights[0].position[1]+12);
 assert.deepEqual(sceneLightProfile({indoors:true}),{ambient:.025,directional:0});
 assert.ok(selectBuildingLights(lights,lights[0].position).length<=4);assert.equal(selectBuildingLights(lights,lights[0].position,{blocked:()=>true}).length,0);
});
test('navigation detours rather than passes through wall',()=>{
 const allowed=(x,z)=>!(Math.abs(x-2)<.49&&z>=-1&&z<=1);
 const path=planLocalRoute([0,0],[4,0],allowed);assert.deepEqual(path.at(-1),[4,0]);assert.ok(path.every(([x,z])=>allowed(x,z)));assert.ok(path.length>4);
});
test('items consume only on effect and preserve input state',()=>{
 const game={inventory:{potion:2,ether:1}},p={hp:65,maxHp:100,mp:80,maxMp:100,alive:true};
 const q=prepareFieldItem(game,p,'potion');assert.equal(q.value,100);assert.equal(q.next.inventory.potion,1);assert.equal(game.inventory.potion,2);assert.equal(prepareFieldItem(game,{...p,hp:100},'potion'),null);
});
test('per-enemy alert responds to obstruction',()=>{
 const e={position:[0,0,0],yaw:0,alertness:0,alive:true};for(let n=0;n<10;n++)updateEnemyAlert(e,0,3,.2,{canSee:()=>false});assert.equal(e.alertState,'unaware');
 for(let n=0;n<10;n++)updateEnemyAlert(e,0,3,.2);assert.equal(e.alertState,'detected');
});
test('fence parts use existing live collision and destruction',()=>{
 const b=bakeBuildings({buildings:[{id:'f',objectId:'arch-assembly-capital-iron-fence',position:[0,0,0],yaw:0,scale:1}]},m);
 const parts=buildingCollision(b),d=createFieldDestruction(b,parts),part=parts.find(p=>p.path.includes('bar-0'));
 assert.ok(part);const hit=d.hit(part,1000);assert.ok(hit?.destroyed);assert.ok(!d.intact().some(p=>p.path===part.path));
});
