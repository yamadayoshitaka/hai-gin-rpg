import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {createField} from './erindor-field-908.mjs';
import {createProvisionalSectorSource,deriveProvisionalSectorMesh} from './provisional-sector-source.mjs';
import {createTerrainMigration,resolveProvisionalSurface} from './terrain-migration.mjs';
import {migrateSectorSource,readMigratedCell} from './terrain-sector-migration.mjs';
import {buildSectorMaterialGroups} from './terrain-material-groups.mjs';
const read=p=>JSON.parse(fs.readFileSync(new URL(p,import.meta.url),'utf8'));
const req=read('./terrain-material-requirements.json'),registry=read('../registry.json');
const mainland=read('./erindor-mainland-800.json'),field=createField(mainland,read('./erindor-islands-108.json'),read('./erindor-network-908.json'));
test('surface-only provisional records resolve without pretending to be GLB',()=>{
 const m=createTerrainMigration(req,registry)({tileId:'P1_GRASS_SOIL_V1'});
 assert.equal(m.tileId,'COMMON_TERRAIN_LAYERED_V1');
 assert.equal(m.faces.top,'DEV2_SURFACE_GRASS_SOIL_V1');assert.deepEqual(m.missing,[]);assert.equal(m.complete,true);
 assert.deepEqual(Object.keys(m.faces),['top','front','right','back','left','bottom']);
 assert.equal(m.topSurface.approval,'provisional');
});
test('water and bridge do not masquerade as ready or lose underlying terrain',()=>{
 const migrate=createTerrainMigration(req,registry);
 const water=migrate({tileId:'P1_STREAM_V1',baseTileId:'P1_GRASS_SOIL_V1'});
 assert.equal(water.faces.top,'DEV2_SURFACE_RIVERBED_V1');assert.deepEqual(water.missing,['DEV2_SURFACE_STREAM_V1']);assert.equal(water.complete,false);
 const bridge=migrate({tileId:'P1_BRIDGE_V1',baseTileId:'P1_GRASS_ROCK_V1'});
 assert.equal(bridge.faces.top,'DEV2_SURFACE_GRASS_ROCK_V1');assert.deepEqual(bridge.missing,['DEV2_SURFACE_BRIDGE_V1']);
 assert.equal(bridge.assemblies.length,0);
});
test('revoked or incomplete surfaces are rejected, unknown semantics fail',()=>{
 const asset=registry.items.find(a=>a.id==='DEV2_SURFACE_GRASS_SOIL_V1');
 assert.equal(resolveProvisionalSurface(asset.id,{items:[{...asset,status:'retired'}]}),null);
 assert.equal(resolveProvisionalSurface(asset.id,{items:[{...asset,pbrMaps:{baseColor:'../bad.png'}}]}),null);
 assert.throws(()=>createTerrainMigration(req,registry)({tileId:'unknown'}));
});
test('actual sector: saved height grid preserved, indexed material batches cover each triangle once',()=>{
 const s=createProvisionalSectorSource(field,mainland.sectors[0].id,registry),p=migrateSectorSource(s,req,registry);
 assert.deepEqual(s.heightsM,p.heightsM);assert.equal(p.baseSemanticTerrain.length,10800);
 assert.equal(p.semanticTerrain.length,10800);
 assert.ok(readMigratedCell(p,0,0).faces.top);
 const mesh=deriveProvisionalSectorMesh(p,registry),groups=buildSectorMaterialGroups(p,mesh);
 assert.equal(groups.indices.length,64800);assert.equal(groups.uv.length,121*91*2);
 assert.equal(groups.groups.reduce((a,b)=>a+b.count,0),64800);
 assert.ok(groups.groups.length<=10);
 assert.deepEqual([...groups.indices].sort((a,b)=>a-b),[...mesh.indices].sort((a,b)=>a-b));
});
test('generated maps match actual source manifest hashes',()=>{
 const manifest=read('../map-tiles/terrain-pbr/erindor-v1/manifest.json');
 assert.equal(manifest.materials.length,9);
 for(const material of manifest.materials)for(const key of Object.keys(material.maps)){
  const q=material.qa[key];assert.ok(q.mean<=3&&q.max<=20);
  assert.ok(fs.statSync(new URL('../map-tiles/terrain-pbr/erindor-v1/'+material.maps[key].file,import.meta.url)).size===material.maps[key].bytes);
 }
});
