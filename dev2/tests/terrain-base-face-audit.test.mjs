import test from 'node:test';
import assert from 'node:assert/strict';
import {auditTerrainBaseFaces} from '../ui/terrain-base-face-audit.mjs';
const baseId='COMMON_TERRAIN_BASE_V2';
function fixture(){
 const basePlacements=Array.from({length:800},(_,i)=>({
   sectorId:'ERD-L-'+String(i+1).padStart(4,'0'),baseDefinitionId:baseId,
   geometry:{gridIndex:[i%40,Math.floor(i/40)]},
   faces:Object.fromEntries(['north','east','south','west'].map(face=>[face,{materials:[]}]))
 }));
 return {baseDefinitionId:baseId,basePlacements,
  sharedVertexGrid:{width:41,height:21,heightsM:Array.from({length:21},()=>Array(41).fill(0))},
  continentBaseShape:{appliesTo:'shared_terrain_geometry'}};
}
const registry={items:[{id:baseId},{id:'CLIFF'}]};
test('800 shared base sectors audit without inventing walls',()=>{
 const result=auditTerrainBaseFaces(fixture(),registry);
 assert.equal(result.sectors,800);
 assert.equal(result.coastlineSideMeshesVerified,false);
 assert.deepEqual(result.unregistered,[]);
});
test('unregistered side material is reported',()=>{
 const data=fixture();
 data.basePlacements[0].faces.east.materials.push({assetId:'NOT_REGISTERED'});
 assert.deepEqual(auditTerrainBaseFaces(data,registry).unregistered,['ERD-L-0001:east:NOT_REGISTERED']);
});
test('duplicate sectors and non-base coastline modifiers are rejected',()=>{
 const data=fixture();
 data.basePlacements[1].geometry.gridIndex=[0,0];
 assert.throws(()=>auditTerrainBaseFaces(data,registry));
 const other=fixture();other.continentBaseShape.appliesTo='independent_object';
 assert.throws(()=>auditTerrainBaseFaces(other,registry));
});
