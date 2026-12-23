import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';import {terrainMesh,placementTransform} from './terrain.mjs';
const {tiles}=JSON.parse(readFileSync(new URL('./tiles.json',import.meta.url)));
assert.equal(tiles.length,10);for(const tile of tiles){const m=terrainMesh(tile,2,2);assert(m.vertices.every(Number.isFinite));assert(m.indices.every(i=>Number.isInteger(i)&&i>=0&&i<m.vertices.length/3));assert.equal(m.indices.length%3,0);assert.equal(m.walkable,tile.walkable);}
assert.throws(()=>terrainMesh(tiles[0],NaN));assert.deepEqual(placementTransform({x:0,z:0,rotation:90},{width:1,cellSizeM:2,cells:[{tile:'grass',height:3}]},new Map(tiles.map(t=>[t.id,t]))),{position:[1,3,1],rotationY:-Math.PI/2});console.log('terrain tests passed');

import {groundAt,moveWalker} from './walk.mjs';const palette=new Map(tiles.map(t=>[t.id,t]));const map={width:3,height:1,cellSizeM:2,cells:[{tile:'grass',height:0},{tile:'water',height:0},{tile:'grass',height:2}]};assert.equal(groundAt(map,palette,2.5,1),null);assert.deepEqual(moveWalker(map,palette,[],{x:1.9,y:0,z:1},.2,0),{x:1.9,y:0,z:1});const blocked=moveWalker(map,palette,[{minX:1.5,maxX:2,minZ:0,maxZ:2,minY:0,maxY:3}],{x:1,y:0,z:1},.4,0);assert(blocked.x>=1&&blocked.x<1.25,'walker must stop before obstacle collision margin');assert.equal(blocked.y,0);assert.equal(blocked.z,1);console.log('walk tests passed');

import {compileMap} from './compile.mjs';import {canPlace} from './footprint.mjs';const draft={width:8,height:8,cellSizeM:2,cells:Array.from({length:64},()=>({tile:'grass',height:0})),instances:[{assetId:'BUILDING_DETAILED_001',x:3,z:3,rotation:0}]};assert(!canPlace(draft,{assetId:'BUILDING_DETAILED_001',x:4,z:3,rotation:90}));assert(!canPlace(draft,{assetId:'BUILDING_DETAILED_001',x:0,z:0,rotation:0}));const compiled=compileMap(draft,palette,new Map([['BUILDING_DETAILED_001',{candidateModel:'house.glb'}]]));assert.equal(compiled.terrain.length,1);assert.equal(compiled.walkCells.length,64);assert.deepEqual(compiled.instances[0].position,[7,0,7]);assert.equal(compiled.models.BUILDING_DETAILED_001,'house.glb');console.log('compiled map and footprint tests passed');

import {locomotionAction} from './avatar-motion.mjs';
const actionMaster=JSON.parse(readFileSync(new URL('../action-master.json',import.meta.url)));
assert.equal(locomotionAction(0,actionMaster).id,'idle');
assert.equal(locomotionAction(.1,actionMaster).id,'walk');
assert.equal(locomotionAction(7,actionMaster).id,'walk');
assert.throws(()=>locomotionAction(-1,actionMaster));
console.log('shared action master locomotion tests passed');

import {smoothTerrainCorners,smoothTerrainCellMesh} from './terrain.mjs';
{
 const high={width:2,height:2,cellSizeM:2,cells:Array.from({length:4},()=>({tile:'cliff',height:42}))};
 assert.deepEqual([...smoothTerrainCorners(high,palette)],Array(9).fill(42),'cliff junctions must not collapse to zero');
 const wet={width:1,height:1,cellSizeM:2,cells:[{tile:'water',height:12}]};
 assert.deepEqual([...smoothTerrainCorners(wet,palette)],[12,12,12,12],'water-only junction must preserve elevation');
 const grass={width:2,height:1,cellSizeM:2,cells:[{tile:'grass',height:10},{tile:'grass',height:12}]};
 const corners=smoothTerrainCorners(grass,palette);
 assert.equal(corners[1],11);assert.equal(corners[4],11);
 const a=smoothTerrainCellMesh(grass,palette,0,0,corners),b=smoothTerrainCellMesh(grass,palette,1,0,corners);
 assert.equal(a.vertices[4],b.vertices[1]);assert.equal(a.vertices[7],b.vertices[10]);
 console.log('terrain corner continuity tests passed');
}

// Material bindings and world-space UVs must survive 2D -> 3D compilation.
import {readFileSync as readMaterialFile} from 'node:fs';
const materialCatalog=JSON.parse(readMaterialFile(new URL('./materials.json',import.meta.url)));
const knownMaterials=new Map(materialCatalog.materials.map(m=>[m.id,m]));
for(const tile of tiles){assert(knownMaterials.has(tile.materialId),`missing material for ${tile.id}`);const material=knownMaterials.get(tile.materialId);assert(Number.isFinite(material.roughness)&&material.roughness>=0&&material.roughness<=1);assert(material.density>0);assert(material.texture?.mode==='procedural',`missing texture spec ${tile.id}`);}
const materialDraft={width:2,height:1,cellSizeM:2,cells:[{tile:'grass',height:0},{tile:'rock',height:1}],instances:[]};
const materialCompiled=compileMap(materialDraft,palette,new Map());
for(const group of materialCompiled.terrain){assert(knownMaterials.has(group.materialId),`unbound group ${group.id}`);if(group.uvs)assert.equal(group.uvs.length,group.vertices.length/3*2);}
assert.equal(materialCompiled.terrain.find(g=>g.id==='grass').materialId,'TERRAIN_GRASS');
assert.equal(materialCompiled.terrain.find(g=>g.id==='rock').materialId,'STONE');
console.log('terrain PBR material and UV binding tests passed');

// Optimized precomputed radius-three rock mask must preserve the legacy mesh exactly.
{
 const w=9,h=7,cells=Array.from({length:w*h},(_,i)=>({tile:i===3*w+4?'rock':'grass',height:Math.sin(i*.3)*.4}));
 const map={width:w,height:h,cellSizeM:2,cells};
 const corners=smoothTerrainCorners(map,palette),mask=new Uint8Array(w*h);
 for(let z=0;z<h;z++)for(let x=0;x<w;x++)if(cells[z*w+x].tile==='rock')for(let dz=-3;dz<=3;dz++)for(let dx=-3;dx<=3;dx++){
  const xx=x+dx,zz=z+dz;if(xx>=0&&xx<w&&zz>=0&&zz<h)mask[zz*w+xx]=1;
 }
 for(let z=0;z<h;z++)for(let x=0;x<w;x++){
  const original=smoothTerrainCellMesh(map,palette,x,z,corners);
  const optimized=smoothTerrainCellMesh(map,palette,x,z,corners,mask);
  assert.deepEqual(optimized.vertices,original.vertices,'rock mask must preserve vertex heights');
  assert.deepEqual(optimized.indices,original.indices,'rock mask must preserve topology');
 }
 console.log('optimized rock neighborhood mesh parity passed');
}

// Water is an overlapping layer above a lower riverbed, with inset shorelines.
import {riverLayerMeshes} from './terrain.mjs';
{
 const river={width:3,height:1,cellSizeM:2,cells:[{tile:'grass',height:1},{tile:'water',height:0},{tile:'grass',height:1}],instances:[]};
 const {water,bed}=riverLayerMeshes(river,1,0);
 assert.equal(water.indices.length,216);
 assert.equal(bed.indices.length,216);
 assert(water.vertices.every(Number.isFinite));
 assert(bed.vertices.every(Number.isFinite));
 assert(Math.min(...water.vertices.filter((_,i)=>i%3===0))>-1,'river shoreline must retract');
 assert(bed.vertices.every((value,i)=>i%3!==1||value<=water.vertices[i]-.04),'riverbed must remain submerged beneath water surface');
 assert(bed.vertices[(3*7+3)*3+1]<bed.vertices[(1*7+3)*3+1],'riverbed center must form a deeper recessed channel');
 for(let i=0;i<water.vertices.length;i+=3){assert.equal(bed.vertices[i],water.vertices[i],'riverbed X must share water shoreline');assert.equal(bed.vertices[i+2],water.vertices[i+2],'riverbed Z must share water shoreline');}
 const compiled=compileMap(river,palette,new Map());
 assert(compiled.terrain.find(g=>g.id==='water').indices.length>0);
 assert(compiled.terrain.find(g=>g.id==='soil').indices.length>0);
 console.log('layered riverbed and irregular shoreline tests passed');
}

// ASSY water presets must change actual water geometry, not only UV flow speed.
{
 const base={width:3,height:1,cellSizeM:2,cells:[{tile:'grass',height:1},{tile:'water',height:0},{tile:'grass',height:1}]};
 const stream=riverLayerMeshes({...base,waterPreset:'stream'},1,0).water.vertices;
 const wide=riverLayerMeshes({...base,waterPreset:'wideRiver'},1,0).water.vertices;
 assert(stream[0]>wide[0],'stream shoreline must inset more than wide river');
 assert(stream.every(Number.isFinite)&&wide.every(Number.isFinite));
 console.log('water ASSY preset geometry widths passed');
}

// Adjacent river tiles must share a continuous water edge, including elevation.
{
 const map={width:2,height:1,cellSizeM:2,cells:[{tile:'water',height:0},{tile:'water',height:0}],instances:[]};
 const left=riverLayerMeshes(map,0,0).water.vertices,right=riverLayerMeshes(map,1,0).water.vertices;
 for(let iz=0;iz<=6;iz++){
  const a=(iz*7+6)*3,b=(iz*7)*3;
  assert.equal(left[a],1,'left water east edge must reach cell boundary');
  assert.equal(right[b],-1,'right water west edge must reach cell boundary');
  assert.equal(left[a+1],right[b+1],'adjacent water elevations must match');
  assert.equal(left[a+2],right[b+2],'adjacent water edge sampling must match');
 }
 console.log('adjacent layered river continuity passed');
}

import {riverFlowAt} from './terrain.mjs';
{
 const map={width:3,height:1,cellSizeM:2,cells:[{tile:'water',height:4},{tile:'water',height:2},{tile:'water',height:1}]};
 assert.deepEqual(riverFlowAt(map,0,0).dx,1);
 assert(riverFlowAt(map,0,0).speed>riverFlowAt(map,1,0).speed);
 assert.deepEqual(riverFlowAt(map,2,0),{dx:0,dz:0,speed:0});
 assert.deepEqual(riverFlowAt({width:1,height:1,cells:[{tile:'grass',height:0}]},0,0),{dx:0,dz:0,speed:0});
 console.log('river downhill flow direction and speed passed');
}

{
 const river={width:3,height:1,cellSizeM:2,cells:[{tile:'water',height:3},{tile:'water',height:2},{tile:'water',height:1}],instances:[]};
 const compiled=compileMap(river,palette,new Map());
 assert(compiled.waterFlow.dx>0,'shared river UV must move downhill');
 assert.equal(compiled.waterFlow.dz,0);
 const pond=compileMap({...river,cells:river.cells.map(c=>({...c,height:1}))},palette,new Map());
 assert.deepEqual(pond.waterFlow,{dx:0,dz:0},'flat pond must not scroll');
 console.log('compiled river GPU flow vector passed');
}

// Indexed river surfaces reuse vertices instead of duplicating every triangle.
{
 const river={width:1,height:1,cellSizeM:2,cells:[{tile:'water',height:0}],instances:[]};
 const compiled=compileMap(river,palette,new Map());
 for(const id of ['water','soil']){
  const group=compiled.terrain.find(g=>g.id===id);
  assert.equal(group.vertices.length/3,49, '6x6 indexed surface has 49 unique vertices');
  assert.equal(group.indices.length,216,'6x6 surface has 72 triangles');
  assert.equal(group.uvs.length,98,'UVs are assigned per unique vertex');
 }
 console.log('indexed layered river surface compaction passed');
}

// Different-height water cells must meet at one shared elevation.
{
 const map={width:2,height:1,cellSizeM:2,cells:[{tile:'water',height:2},{tile:'water',height:0}]};
 const left=riverLayerMeshes(map,0,0).water.vertices,right=riverLayerMeshes(map,1,0).water.vertices;
 for(let iz=0;iz<=6;iz++){
  const a=(iz*7+6)*3,b=(iz*7)*3;
  assert(Math.abs(left[a+1]-right[b+1])<1e-9,'sloping river cells must meet without cracks');
 }
 assert(left[1]>left[4],'upstream surface must slope toward downstream');
 console.log('sloping river edge continuity passed');
}

// Four river tiles at different elevations must share one central junction.
{
 const map={width:2,height:2,cellSizeM:2,cells:[{tile:'water',height:4},{tile:'water',height:1},{tile:'water',height:2},{tile:'water',height:0}]};
 const meshes=[riverLayerMeshes(map,0,0).water,riverLayerMeshes(map,1,0).water,riverLayerMeshes(map,0,1).water,riverLayerMeshes(map,1,1).water];
 const at=(mesh,u,v)=>mesh.vertices.slice((v*7+u)*3,(v*7+u)*3+3);
 const corners=[at(meshes[0],6,6),at(meshes[1],0,6),at(meshes[2],6,0),at(meshes[3],0,0)];
 for(const vertex of corners.slice(1))assert(Math.abs(vertex[1]-corners[0][1])<1e-9,'four-way river junction must share height');
 assert(Math.abs(corners[0][1]-(4+1+2+0)/4-.015)<1e-9);
 console.log('four-way river junction elevation continuity passed');
}

// Asymmetric banks must not create horizontal cracks along a shared river edge.
{
 const map={width:2,height:2,cellSizeM:2,cells:[{tile:'grass',height:1},{tile:'water',height:0},{tile:'water',height:0},{tile:'water',height:0}]};
 const left=riverLayerMeshes(map,0,1).water.vertices,right=riverLayerMeshes(map,1,1).water.vertices;
 for(let iz=0;iz<=6;iz++){
  const a=(iz*7+6)*3,b=(iz*7)*3;
  assert(Math.abs(left[a+2]-right[b+2])<1e-9,'shared river edge must have matching horizontal shoreline');
 }
 console.log('asymmetric riverbank shared edge continuity passed');
}

// Shared north/south river edges must match even beside asymmetric dry banks.
{
 const map={width:2,height:2,cellSizeM:2,cells:[{tile:'grass',height:1},{tile:'water',height:1},{tile:'water',height:0},{tile:'water',height:0}]};
 const top=riverLayerMeshes(map,1,0).water.vertices,bottom=riverLayerMeshes(map,1,1).water.vertices;
 for(let ix=0;ix<=6;ix++){
  const a=(6*7+ix)*3,b=ix*3;
  assert(Math.abs(top[a]-bottom[b])<1e-9,'shared river edge must match x position');
  assert(Math.abs(top[a+1]-bottom[b+1])<1e-9,'shared river edge must match height');
 }
 console.log('asymmetric north-south river seam continuity passed');
}

// Water ASSY foam is compiled only along land-facing river banks, never interior seams.
{
 const map={width:2,height:1,cellSizeM:2,cells:[{tile:'water',height:0},{tile:'water',height:0}],instances:[]};
 const compiled=compileMap(map,palette,new Map());
 const foam=compiled.terrain.find(g=>g.id==='water-foam');
 assert(foam&&foam.vertices.length>0,'shoreline foam must be compiled');
 assert.equal(foam.vertices.length/3,144,'two adjacent water cells have 36 exposed boundary segments');
 assert.equal(foam.indices.length,216,'foam is batched into indexed quads');
 assert(foam.vertices.every(Number.isFinite));
 console.log('batched water ASSY shoreline foam passed');
}

// Riverbank stones are deterministic and batched, without modifying water/soil topology.
{
 const map={width:1,height:1,cellSizeM:2,cells:[{tile:'water',height:0}],instances:[]};
 const compiled=compileMap(map,palette,new Map());
 const stones=compiled.terrain.find(g=>g.id==='water-bank-rock');
 assert(stones,'riverbank stone group exists');
 assert.equal(stones.vertices.length/3,5,'one exposed bank stone uses five shared vertices');
 assert.equal(stones.indices.length,18,'stone uses six indexed faces');
 assert(stones.vertices.every(Number.isFinite));
 console.log('batched riverbank stone geometry passed');
}
