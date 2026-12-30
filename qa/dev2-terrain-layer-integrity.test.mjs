import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const terrain=JSON.parse(readFileSync(new URL('../dev2/erindor-natural-base-placements.json',import.meta.url),'utf8'));
const bases=terrain.basePlacements;
const grid=terrain.sharedVertexGrid;

test('all 800 sectors use the same registered three-layer terrain base',()=>{
 assert.equal(bases.length,800);
 assert.equal(new Set(bases.map(b=>b.sectorId)).size,800);
 assert.ok(terrain.baseDefinitionId);
 for(const base of bases){
  assert.equal(base.baseDefinitionId,terrain.baseDefinitionId,base.sectorId);
  assert.equal(base.geometry.sharedVertexGridId,grid.id,base.sectorId);
  assert.deepEqual(base.layerStack.map(layer=>layer.layer),[1,2,3],base.sectorId);
  assert.equal(base.layerStack[0].source,'geometry',base.sectorId);
  assert.equal(base.layerStack[1].source,'faces.top.materials',base.sectorId);
  assert.equal(base.layerStack[2].source,'surfaceObjectPlacements',base.sectorId);
  assert.ok(Array.isArray(base.surfaceObjectPlacements),base.sectorId);
 }
});

test('terrain grid covers all 800 unique cells without holes',()=>{
 assert.equal(grid.heightsM.length,grid.height);
 for(const row of grid.heightsM){
  assert.equal(row.length,grid.width);
  assert.ok(row.every(Number.isFinite));
 }
 assert.equal((grid.width-1)*(grid.height-1),800);
 const cells=new Set();
 for(const base of bases){
  const [x,z]=base.geometry.gridIndex;
  assert.ok(Number.isInteger(x)&&x>=0&&x<grid.width-1);
  assert.ok(Number.isInteger(z)&&z>=0&&z<grid.height-1);
  const key=x+':'+z;
  assert.equal(cells.has(key),false,'duplicate cell '+key);
  cells.add(key);
 }
 assert.equal(cells.size,800);
});

test('each terrain collision surface uses the shared layer-one corner heights',()=>{
 for(const base of bases){
  const [x,z]=base.geometry.gridIndex;
  const expected=[grid.heightsM[z][x],grid.heightsM[z][x+1],grid.heightsM[z+1][x+1],grid.heightsM[z+1][x]];
  assert.deepEqual(base.geometry.cornerHeightsM,expected,base.sectorId);
  assert.equal(base.geometry.collision.mode,'heightfield',base.sectorId);
  assert.equal(base.geometry.cornerOrder,'NW_NE_SE_SW',base.sectorId);
 }
});
