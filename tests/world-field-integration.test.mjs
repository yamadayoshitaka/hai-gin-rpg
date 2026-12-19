import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createFieldCombat} from '../src/world-field-combat.mjs';
import {createFieldDestruction,fieldDestructiblePart} from '../src/world-field-destruction.mjs';
import {bakeBuildings,buildingCollision} from '../src/map-studio-buildings.mjs';
import {prepareObjectRegistry,objectMasterRevision,registeredBuildingDefinition,registerOptimizedMaster,objectOptimizationPolicy} from '../src/object-registration-optimization.mjs';
import {protectedActorMesh} from '../src/world-quality-actor.mjs';
const enemy=(id='enemy')=>({id,position:[2,0,0],yaw:0,speed:0});
test('automatic combat entry, real action runtime, guard, cooldown, death persistence and exit',()=>{
 const states=new Map(),c=createFieldCombat({width:120,height:120,enemyStates:states});const e=enemy();c.bind([e]);
 assert(!c.tick(.1,20,0,0).active);assert(c.tick(.1,0,0,0).active);assert(c.player.hp<100);assert(c.guard());assert(c.attack());assert(e.hp<100);assert.equal(c.attack(),false);
 for(let k=0;k<60&&e.alive;k++){c.tick(.1,0,0,0,{hp:100});c.attack();}
 for(let k=0;k<600&&e.alive;k++){c.tick(.1,0,0,0,{hp:100});c.attack();}
 assert.equal(e.alive,false);assert.equal(states.get(e.id).hp,0);const next=enemy();const d=createFieldCombat({width:120,height:120,enemyStates:states});d.bind([next]);assert.equal(next.alive,false);assert.equal(d.tick(.1,0,0,0).active,false);
});
test('combat cannot cross wall or vertical floor and respects manual range',()=>{
 const c=createFieldCombat({width:120,height:120});const e=enemy();c.bind([e]);assert(!c.tick(.1,0,0,0,{canHit:()=>false}).active);assert(!c.tick(.1,0,4,0).active);assert(c.tick(.1,5,0,0).active);assert(!c.attack());});
const master=JSON.parse(fs.readFileSync(new URL('../data/map-studio/objects.json',import.meta.url)));
test('all current object types register through common optimizer, source remains unchanged',()=>{
 const before=objectMasterRevision(master),registry=prepareObjectRegistry(master);
 assert.equal(Object.keys(registry.records).length,master.objects.length);assert.equal(Object.keys(registry.definitions).length,master.objects.filter(o=>o.model.type==='building-assembly').length);assert(Object.values(registry.records).every(o=>o.status==='prepared'));
 assert.equal(objectMasterRevision(master),before);const id=Object.keys(registry.definitions)[0],r=registerOptimizedMaster(master,{ids:[id]});const d=registeredBuildingDefinition(r,id);assert(d.leaves.length>0);assert(d.groups.length<=d.leaves.length);assert.equal(r.optimizationRegistry.revision,before);
 const edited=structuredClone(r);edited.objects[0].name+=' changed';assert.equal(registeredBuildingDefinition(edited,id),null);assert.equal(objectOptimizationPolicy({model:{type:'glb'}}).requiresOfflineQA,true);
});
test('destroy actual registered part; collision is removed without changing source',()=>{
 const registry=prepareObjectRegistry(master),id=Object.keys(registry.definitions).find(k=>registry.definitions[k].leaves.some(l=>fieldDestructiblePart(l)&&l.collision));
 assert(id,'No destructible collision part in current master');
 const baked=bakeBuildings({buildings:[{id:'placed',objectId:id,position:[10,0,10]}]},master),parts=buildingCollision(baked),states=new Map(),d=createFieldDestruction(baked,parts,states);
 const leaf=baked.definitions[id].leaves.find(l=>fieldDestructiblePart(l)&&l.collision),part=parts.find(p=>p.path==='placed/'+leaf.path),state=d.hit(part,fieldDestructiblePart(leaf).destruction.durability);
 assert(state.destroyed);assert(!d.intact().some(p=>p.path===part.path));assert(d.destroyed().has(part.path));assert.equal(parts.length,d.intact().length+1);assert.equal(d.hit(part,10),null);assert.equal(createFieldDestruction(baked,parts,states).intact().length,parts.length-1);
});
test('head, hair, skinned and morph meshes cannot be simplified',()=>{
 const g={index:{},attributes:{position:{}},morphAttributes:{}},box={max:{y:.5}},mesh={name:'armor',geometry:g,material:{}};
 assert(!protectedActorMesh(mesh,1.2,box));for(const x of [{name:'face'},{name:'wig'},{isSkinnedMesh:true},{geometry:{...g,morphAttributes:{position:[{}]}}},{material:{transparent:true}}])assert(protectedActorMesh({...mesh,...x},1.2,box));assert(protectedActorMesh(mesh,1.2,{max:{y:1.5}}));
});

test('two of four authored support faces release dependent parts and preserve fall state',()=>{
 const faces=['a','b','c','d'],paths=[...faces,'roof'];const leaves=paths.map(path=>({path,material:'wood',collision:{type:'box'},destruction:{enabled:true,durability:10}}));const baked={placements:[{id:'p',objectId:'house'}],definitions:{house:{leaves,supportGroups:[{id:'roof',faces,dependents:['roof']}]}}};const parts=paths.map((path,i)=>({path:'p/'+path,min:[i,2,0],max:[i+1,3,1]}));const states=new Map(),d=createFieldDestruction(baked,parts,states);d.hit(parts[0],10);assert.deepEqual(d.releaseUnsupported(),[]);d.hit(parts[1],10);assert.deepEqual(d.releaseUnsupported(),['p/roof']);assert(!d.intact().includes(parts[4]));const falls=d.stepFalls(.1);assert(falls[0].position[1]<0);const restored=createFieldDestruction(baked,parts,states);assert(!restored.intact().includes(parts[4]));assert(restored.stepFalls(.1)[0].position[1]<falls[0].position[1]);
});
test('registered animated GLB remains protected',()=>{for(const flag of ['skinned','animated','morphTargets'])assert.equal(objectOptimizationPolicy({model:{type:'glb',[flag]:true}}).method,'protected-rig');});

test('registered house has four wall faces and a rear-wall clock attachment',()=>{const d=prepareObjectRegistry(master,{ids:['arch-assembly-house']}).definitions['arch-assembly-house'];assert.equal(d.supportGroups[0].faces.length,4);assert(d.supportGroups[0].faces.some(f=>f.length>1));assert.equal(d.attachments[0].support,'arch-assembly-house/rear');assert.equal(d.attachments[0].dependents.length,3);});
test('multipart wall counts only when all its structural members fail; single attachment releases immediately',()=>{const paths=['a','b','c','d','e','roof','clock'];const leaves=paths.map(path=>({path,material:'wood',collision:{type:'box'},destruction:{enabled:true,durability:10}}));const baked={placements:[{id:'p',objectId:'h'}],definitions:{h:{leaves,supportGroups:[{id:'r',faces:[['a','b'],['c'],['d'],['e']],dependents:['roof']}],attachments:[{support:'c',dependents:['clock']}]}}};const parts=paths.map((path,i)=>({path:'p/'+path,min:[i,2,0],max:[i+1,3,1]}));const d=createFieldDestruction(baked,parts);d.hit(parts[0],10);d.hit(parts[2],10);assert.deepEqual(d.releaseUnsupported(),['p/clock']);d.hit(parts[1],10);assert.deepEqual(d.releaseUnsupported(),['p/roof']);});

test('field fire uses legacy damage, rain extinguishes and char survives reload',()=>{const leaf={path:'wall',material:'wood',collision:{type:'box'},destruction:{enabled:true,durability:120}};const baked={placements:[{id:'p',objectId:'h'}],definitions:{h:{leaves:[leaf]}}};const part={path:'p/wall',min:[0,0,0],max:[1,2,1]};const states=new Map();const d=createFieldDestruction(baked,[part],states);assert.equal(d.ignite(part),true);assert.equal(d.fireVisuals().length,1);d.advanceFire(1,'clear');assert(states.get(part.path).hp<120);d.advanceFire(1,'rain');assert.equal(d.fireVisuals().length,0);assert(createFieldDestruction(baked,[part],states).charredPaths().has(part.path));});
