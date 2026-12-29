import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const data=JSON.parse(readFileSync(new URL('../erindor-natural-base-placements.json',import.meta.url),'utf8'));
const coast=data.continentBaseShape;
const radius=(u,v)=>{const x=(u-coast.centerUV[0])/coast.radiusUV[0],z=(v-coast.centerUV[1])/coast.radiusUV[1],a=Math.atan2(z,x);return Math.hypot(x,z)/(1+coast.harmonics.reduce((n,h)=>n+h.amplitude*Math[h.kind](h.frequency*a+h.phase),0))};
test('800 unique terrain bases and shared 41 by 21 vertex grid',()=>{
 assert.equal(data.basePlacements.length,800);
 assert.equal(new Set(data.basePlacements.map(x=>x.basePlacementId)).size,800);
 assert.equal(data.sharedVertexGrid.heightsM.length,21);
 for(const row of data.sharedVertexGrid.heightsM)assert.equal(row.length,41);
});
test('all three terrain layers use canonical geometry, surface and objects',()=>{
 for(const base of data.basePlacements){
  const layers=base.layerStack;
  assert.deepEqual(layers.map(x=>x.layer),[1,2,3]);
  assert.deepEqual(layers.map(x=>x.type),['shared_terrain_geometry','base_surface_texture','base_surface_objects']);
  assert.equal(layers[0].heightSource,'sharedVertexGrid');
  assert.equal(layers[1].source,'faces.top.materials');
  assert.equal(layers[2].source,'surfaceObjectPlacements');
  assert.ok(Array.isArray(base.surfaceObjectPlacements));
  for(const placement of base.faces.top.materials)assert.ok(placement.assetId);
 }
});
test('coastline is irregular, bounded, and ocean lies below sea level',()=>{
 assert.equal(coast.type,'irregular_rounded_continent');
 assert.ok(coast.oceanFloorHeightM<coast.seaLevelM);
 assert.ok(radius(.5,.5)<coast.coastFadeStart);
 for(const [u,v] of [[0,0],[1,0],[0,1],[1,1]])assert.ok(radius(u,v)>coast.coastFadeEnd);
 const samples=Array.from({length:36},(_,i)=>{const a=i*Math.PI/18;return 1+coast.harmonics.reduce((n,h)=>n+h.amplitude*Math[h.kind](h.frequency*a+h.phase),0)});
 assert.ok(Math.max(...samples)-Math.min(...samples)>.12);
 assert.equal(new Set(coast.islands.map(x=>x.id)).size,coast.islands.length);
 for(const island of coast.islands){assert.ok(island.peakHeightM>coast.seaLevelM);assert.ok(radius(...island.centerUV)>coast.coastFadeStart)}
});
