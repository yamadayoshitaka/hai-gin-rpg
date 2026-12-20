import fs from 'node:fs';
import {pathToFileURL} from 'node:url';
import assert from 'node:assert/strict';
import {gridParts} from '../../src/product-game/building-compiler.mjs';
import {bakeBuildings,buildingCollision,buildingBlocked,createBuildingDoorRegistry} from '../../src/product-game/map-studio-buildings.mjs';

// Preserve the explicit, already authored garden-house improvements. The
// compiler otherwise selects the obsolete grid and silently discards them.
export const accessDoorPlan=[
 {id:'arch-assembly-tavern',feature:'entry',position:[0,.25,7.75],width:1.8,height:2.52},
 {id:'arch-assembly-inn',feature:'entry',position:[0,.25,8.75],width:1.8,height:2.52},
 {id:'arch-assembly-church',feature:'entry',position:[0,.25,13.75],width:1.8,height:2.52},
 {id:'arch-assembly-manor',feature:'entry',position:[0,.25,12.25],width:1.8,height:2.52},
 {id:'arch-assembly-clock-tower',feature:'entry',position:[0,.3,2.25],width:1.8,height:2.45}
];
const same=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
export function prepareRemainingAccess(master){
 const idx=new Map(master.objects.map(o=>[o.id,o]));
 assert.equal(idx.size,master.objects.length);
 const garden=idx.get('arch-assembly-house-garden').design;
 const changes=[];
 if(garden.grid){
  const old=gridParts(master,garden.grid),byId=new Map(garden.parts.map(p=>[p.id,p]));
  assert.equal(byId.size,garden.parts.length);
  for(const p of old){
   const existing=byId.get(p.id);
   if(!existing){assert.equal(p.id,'upper-opening-post-7','unexpected omitted grid component');continue;}
   for(const k of ['objectId','position','scale','rotation'])assert.ok(same(existing[k],p[k]),'mismatched grid part '+p.id+' '+k);
  }
  for(const id of ['upper-stair-landing','entry-door-open-preview','interior-rug-room1','interior-rug-room2'])assert.ok(byId.has(id),id);
  delete garden.grid;changes.push('garden-house-authoritative-parts');
 }
 assert.ok(idx.get('arch-assembly-door')?.design?.doorBindings?.length);
 for(const plan of accessDoorPlan){
  const d=idx.get(plan.id)?.design;assert.ok(d?.parts&&!d.grid,plan.id);
  const feature=d.mapFeatures?.find(f=>f.type==='entrance'&&f.id===plan.feature);
  if(!feature){
   assert.equal(plan.id,'arch-assembly-clock-tower');
   (d.mapFeatures??=[]).push({id:plan.feature,type:'entrance',name:'入口',position:plan.position.slice(),floor:1});
   changes.push(plan.id+':entry');
  }else assert.ok(Math.abs(feature.position[2]-plan.position[2])<=.3&&feature.position[0]===plan.position[0]&&feature.position[1]===plan.position[1],plan.id+' entrance moved');
  const part={id:'entry-operable-door',objectId:'arch-assembly-door',position:plan.position,scale:[plan.width,plan.height/2.1,1],rotation:[0,0,0]};
  const existing=d.parts.find(p=>p.id===part.id);
  if(existing){assert.ok(same(existing,part),plan.id+' door drift');continue;}
  assert.ok(!d.parts.some(p=>p.objectId==='arch-assembly-door'),plan.id+' existing door');
  d.parts.push(part);changes.push(plan.id+':door');
 }
 return changes;
}
export function verifyAccessDoors(master){
 const plans=[...accessDoorPlan,{id:'arch-assembly-house-garden',position:[0,.25,4.875]}];
 for(const plan of plans){
  const baked=bakeBuildings({buildings:[{id:'test',objectId:plan.id,position:[0,0,0],yaw:0,scale:1}]},master);
  const defs=baked.definitions[plan.id],door=createBuildingDoorRegistry(baked).find(d=>d.id.includes('entry-'));
  assert.ok(door,plan.id+' missing compiled door');
  const closed=door.state.pose(),colliders=buildingCollision(baked),[x,y,z]=plan.position;
  assert.ok(buildingBlocked(closed.collision,x,z,y,.28,1.75),plan.id+' closed door does not block');
  assert.ok(buildingBlocked(colliders,x,z,y,.28,1.75),plan.id+' missing closed collision');
  door.state.toggle();for(let i=0;i<20;i++)door.state.tick(.1,[],()=>true);
  const open=door.state.pose(),moved=new Map(open.collision.map(p=>[p.path,p]));
  const live=colliders.map(p=>moved.get(p.path)??p);
  for(let dz=-.8;dz<=.801;dz+=.1)
    assert.equal(buildingBlocked(live,x,z+dz,y,.28,1.75),false,plan.id+' open center path z='+dz.toFixed(2));
  if(plan.id==='arch-assembly-house-garden'){
   for(const id of ['upper-stair-landing','interior-rug-room1','interior-rug-room2'])
    assert.ok(defs.leaves.some(p=>p.path.includes('/'+id)),id+' still ignored');
  }
 }
}
if(process.argv[1]&&import.meta.url===pathToFileURL(process.argv[1]).href){
 const file='data/map-studio/objects.json',original=fs.readFileSync(file,'utf8'),master=JSON.parse(original);
 const changes=prepareRemainingAccess(master);
 verifyAccessDoors(master);
 assert.deepEqual(prepareRemainingAccess(master),[],'batch is not idempotent');
 if(changes.length&&process.argv.includes('--apply'))fs.writeFileSync(file,JSON.stringify(master,null,2)+'\n');
 console.log(JSON.stringify({changes,applied:process.argv.includes('--apply'),verified:true}));
}
