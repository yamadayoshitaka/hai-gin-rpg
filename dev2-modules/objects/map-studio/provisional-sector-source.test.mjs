import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';
import {createField} from './erindor-field-908.mjs';
import {createProvisionalSectorSource,deriveProvisionalSectorMesh,COMMON_BASE} from './provisional-sector-source.mjs';
const read=n=>JSON.parse(readFileSync(new URL(n,import.meta.url),'utf8'));
const registry=read('../registry.json'),mainland=read('./erindor-mainland-800.json');
const field=createField(mainland,read('./erindor-islands-108.json'),read('./erindor-network-908.json'));
test('800 mainland definitions stay unchanged and old IDs are semantics only',()=>{assert.equal(mainland.sectors.length,800);assert.equal(new Set(mainland.sectors.map(x=>x.id)).size,800);const s=createProvisionalSectorSource(field,mainland.sectors[0].id,registry);assert.equal(s.semanticTerrain.length,10800);assert.equal(s.baseAssetId,COMMON_BASE);assert.equal(s.materialStatus,'unmapped');assert.equal(s.heightsM.length,91);assert.ok(s.heightsM.every(row=>row.length===121));assert.ok(s.semanticTerrain.some(id=>!registry.items.some(x=>x.id===id)));const m=deriveProvisionalSectorMesh(JSON.parse(JSON.stringify(s)),registry);assert.equal(m.positions.length,121*91*3);assert.equal(m.indices.length,10800*6);assert.equal(m.provisional,true);assert.equal(m.materialStatus,'unmapped');});
test('shared 2D heights match across adjacent sector boundaries',()=>{const a=mainland.sectors.find(s=>mainland.sectors.some(t=>t.x===s.x+1&&t.z===s.z));const b=mainland.sectors.find(t=>t.x===a.x+1&&t.z===a.z);const x=createProvisionalSectorSource(field,a.id,registry),y=createProvisionalSectorSource(field,b.id,registry);assert.deepEqual(x.heightsM.map(r=>r[120]),y.heightsM.map(r=>r[0]));});
test('missing base and withdrawn base stop both source and mesh',()=>{const s=createProvisionalSectorSource(field,mainland.sectors[0].id,registry);const withdrawn={items:registry.items.map(x=>x.id===COMMON_BASE?{...x,temporaryApproval:false}:x)};assert.throws(()=>createProvisionalSectorSource(field,s.sectorId,withdrawn));assert.throws(()=>deriveProvisionalSectorMesh(s,withdrawn));assert.throws(()=>deriveProvisionalSectorMesh({...s,baseAssetId:'P1_FOREST_GRASS_V1'},registry));});

import {readCellOverride,writeCellOverride} from './provisional-cell-overrides.mjs';
test('sparse cell edits round trip and clear without affecting other cells',()=>{
 const s=createProvisionalSectorSource(field,mainland.sectors[0].id,registry);
 const config={objectId:COMMON_BASE,dimensionsM:{width:4,depth:4,height:1},faces:{top:{layers:[{id:'a',type:'instanced_object',assetId:COMMON_BASE,regionUV:[0,0,1,1]}]}}};
 const a=writeCellOverride(s,119,89,config,registry);
 assert.equal(s.faceOverrides.length,0);assert.equal(a.faceOverrides.length,1);
 assert.deepEqual(readCellOverride(JSON.parse(JSON.stringify(a)),119,89),config);
 assert.equal(readCellOverride(a,0,0),null);
 assert.equal(writeCellOverride(a,119,89,{...config,faces:{}},registry).faceOverrides.length,0);
 assert.throws(()=>writeCellOverride(a,120,89,config,registry));
 assert.throws(()=>writeCellOverride(a,0,0,{...config,faces:{top:{layers:[{id:'b',assetId:'UNKNOWN'}]}}},registry));
});
