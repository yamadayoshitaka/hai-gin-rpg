import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveTerrainPBR} from './terrain-pbr-gate.mjs';
import {FACES} from './face-layer-runtime.mjs';
const faces=Object.fromEntries(FACES.map(x=>[x,[]]));
faces.top=[{type:'pbr_surface',active:true,assetId:'grass'}];
const evaluated={faces};
const maps={baseColor:'map-tiles/textures/grass_base.png',normal:'map-tiles/textures/grass_normal.png',roughness:'map-tiles/textures/grass_rough.png'};
const base={id:'grass',status:'approved',approved:true,photorealApproved:true,active:true,temporaryApproval:false,pbrMaps:maps};
test('unregistered PBR surface is never ready',()=>assert.equal(resolveTerrainPBR(evaluated,{items:[]}).top.ready,false));
test('approved complete PBR map set is eligible',()=>assert.equal(resolveTerrainPBR(evaluated,{items:[base]}).top.ready,true));
test('candidate, temporary, partial or unsafe PBR map sets are rejected',()=>{
 for(const delta of [{status:'candidate'},{temporaryApproval:true},{photorealApproved:false},{pbrMaps:{...maps,normal:null}},{pbrMaps:{...maps,normal:'../bad.png'}}]){
  assert.equal(resolveTerrainPBR(evaluated,{items:[{...base,...delta}]}).top.ready,false);
 }
});
test('multiple active surfaces require layered shader',()=>{
 const duplicate={faces:{...faces,top:[...faces.top,{...faces.top[0],assetId:'rock'}]}};
 assert.throws(()=>resolveTerrainPBR(duplicate,{items:[base]}),/layered shader/);
});
