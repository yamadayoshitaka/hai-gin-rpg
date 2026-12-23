import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {buildContinent} from './generate-continent.mjs';
import {resolvedLocomotion,bindLocomotionClips,transitionLocomotion} from './avatar-motion.mjs';
const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url))),master=JSON.parse(readFileSync(new URL('../action-master.json',import.meta.url)));
test('50 unique connected regions, 60000 explicit placements, shared global land edge heights',()=>{
 const {areas,report}=buildContinent(registry);
 assert.equal(areas.length,50);assert.equal(report.terrain,60000);assert.deepEqual(report.worldSizeM,[800,300]);
 assert.equal(new Set(areas.map(a=>a.areaId)).size,50);assert.equal(report.caves,1);assert.equal(report.guardrails,37);assert(report.landSeamSamples>5000);assert(report.maxLandSeamErrorM<.001);
 const railIds=new Set(registry.items.filter(a=>a.placementRole==='road_guardrail').map(a=>a.id)),rails=areas.flatMap(a=>a.placements.filter(p=>railIds.has(p.assetId)).map(p=>({...p,gx:p.x+a.originCells.x,gz:p.z+a.originCells.z}))).sort((a,b)=>a.gx-b.gx);
 for(let i=1;i<rails.length;i++){const a=rails[i-1],b=rails[i];assert.equal(a.gx+1,b.gx);const endA=a.height+Math.sin(a.roll*Math.PI/180)*a.scale[0],startB=b.height-Math.sin(b.roll*Math.PI/180)*b.scale[0];assert(Math.abs(endA-startB)<.002);}
 assert(rails.some(x=>Math.abs(x.roll)>1));
});
test('retired structures cannot be silently recreated',()=>{
 const r=structuredClone(registry);r.items.find(a=>a.placementRole==='cave_tunnel').status='deleted';
 assert.throws(()=>buildContinent(r),/未登録/);
});
test('master-selected action alone drives animation; no first-clip fallback',()=>{
 const clips=[{name:'combat_idle'},{name:'walk'},{name:'run'}],b=bindLocomotionClips(clips,master);
 assert.equal(resolvedLocomotion(0,master,b).clip,null);
 assert.equal(resolvedLocomotion(8,master,b).clip.name,'walk'); // run disabled in master
 const enabled=structuredClone(master);enabled.policy.locomotion.runEnabled=true;
 assert.equal(resolvedLocomotion(8,enabled,b).clip.name,'run');
 let stopped=false;assert.equal(transitionLocomotion({stop(){stopped=true}},null),null);assert(stopped);
});
