import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';

const read=path=>JSON.parse(readFileSync(new URL('../'+path,import.meta.url),'utf8'));
const world=read('dev2/erindor-natural-base-placements.json');
const sectors=read('dev2/erindor-800-sectors.json');
const network=read('dev2/erindor-stage-road-network.json');

test('one registered Erindor continent owns all and only the 800 2D canonical sector cells',()=>{
 assert.equal(world.basePlacements.length,800);
 assert.equal(sectors.sectors.length,800);
 assert.equal(world.sharedVertexGrid?.width,41);
 assert.equal(world.sharedVertexGrid?.height,21);
 assert.equal(world.sharedVertexGrid.heightsM.length,21);
 assert.ok(world.sharedVertexGrid.heightsM.every(row=>row.length===41&&row.every(Number.isFinite)));
 assert.equal(world.continentBaseShape?.type,'irregular_rounded_continent');
 assert.equal(world.layerStackDefinition?.sourceOfTruth,'basePlacements');
 const cells=new Set(),ids=new Set(),ref=new Map(sectors.sectors.map(s=>[s.id,s]));
 for(const base of world.basePlacements){
  const id=base.sectorId,[gx,gz]=base.geometry.gridIndex;
  assert.match(id,/^ERD-L-\d{4}$/);
  assert.ok(Number.isInteger(gx)&&gx>=0&&gx<40&&Number.isInteger(gz)&&gz>=0&&gz<20,id);
  assert.ok(!ids.has(id)&&!cells.has(gx+':'+gz),id+' duplicates sector/cell');
  ids.add(id);cells.add(gx+':'+gz);
  assert.deepEqual(ref.get(id)?.index,[gx,gz],id+' mismatched grid index');
  assert.ok(base.layerStack?.map(x=>x.layer).join(',')==='1,2,3',id);
 }
 assert.equal(cells.size,800);
 assert.deepEqual(new Set(ref.keys()),ids);
});

test('all registered road stages use unique canonical IDs and lie in their actual sector',()=>{
 assert.equal(network.coordinateSystem,'WORLD_XZ_METERS');
 const index=new Map(world.basePlacements.map(b=>[b.sectorId,b.geometry.gridIndex]));
 const stageIds=new Set();
 assert.ok(network.stages.length>=80);
 for(const s of network.stages){
  assert.match(s.id,/^ERD-STAGE-\d{3}$/);
  assert.ok(!stageIds.has(s.id),'duplicate road stage ID '+s.id);stageIds.add(s.id);
  const cell=index.get(s.sectorId);assert.ok(cell,'unregistered stage sector '+s.sectorId);
  assert.ok([s.x,s.z].every(Number.isFinite));
  assert.ok(s.x>=cell[0]*256&&s.x<=(cell[0]+1)*256);
  assert.ok(s.z>=cell[1]*256&&s.z<=(cell[1]+1)*256);
 }
});

test('all 105 road IDs and endpoints match the registered stage graph without phantom edges',()=>{
 assert.equal(network.roads.length,105);
 const stages=new Map(network.stages.map(s=>[s.id,s]));
 const ids=new Set();
 for(const road of network.roads){
  assert.ok(road.id&&!ids.has(road.id),'road ID invalid/duplicate');ids.add(road.id);
  const from=stages.get(road.fromStageId),to=stages.get(road.toStageId);
  assert.ok(from&&to&&from!==to,'road endpoint not registered '+road.id);
  assert.ok(Array.isArray(road.centerline)&&road.centerline.length>=2);
  const first=road.centerline[0],last=road.centerline.at(-1);
  assert.ok(Math.hypot(first.x-from.x,first.z-from.z)<0.001,road.id+' start stage drift');
  assert.ok(Math.hypot(last.x-to.x,last.z-to.z)<0.001,road.id+' end stage drift');
  assert.ok(road.centerline.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.z)),road.id);
  assert.ok(Number.isFinite(road.widthM)&&road.widthM>0);
 }
 // Separate disconnected registered road components may exist; joining them
 // without 2D design approval is not permitted.
});
