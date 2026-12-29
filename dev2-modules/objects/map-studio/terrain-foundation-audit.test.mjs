import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
const read=p=>JSON.parse(fs.readFileSync(new URL(p,import.meta.url),'utf8'));
const audit=read('./erindor-mainland-800-audit.json');
const index=read('./erindor-mainland-800-material-index.json');
const registry=read('../registry.json');
const req=read('./terrain-material-requirements.json');
const manifest=read('../map-tiles/terrain-pbr/erindor-v1/manifest.json');
test('800-sector foundational geometry and semantic totals are consistent',()=>{
 assert.equal(audit.sectors,800);assert.equal(audit.cells,800*120*90);
 assert.equal(Object.values(audit.semanticCounts).reduce((a,b)=>a+b,0),audit.cells);
 assert.equal(Object.values(audit.baseSemanticCounts).reduce((a,b)=>a+b,0),audit.cells);
 assert.equal(audit.sectorSummaries.length,800);
 assert.equal(new Set(audit.sectorSummaries.map(s=>s.id)).size,800);
 for(const s of audit.sectorSummaries)assert.equal(Object.values(s.semanticCounts).reduce((a,b)=>a+b,0),10800);
 assert.equal(audit.sharedEdgePairs,1534);
});
test('800 sector surface palette is fully indexed without hiding overlays',()=>{
 assert.equal(index.sectorsExamined,800);assert.equal(index.topSurfaceMappedCells,8640000);
 assert.equal(index.sectors.length,800);
 assert.equal(index.completeSurfaceAndOverlaySectors+index.partialSectors,800);
 assert.equal(index.sectors.filter(s=>s.missingMaterials.length>0).length,index.partialSectors);
 const rows=new Map(registry.items.map(r=>[r.id,r]));
 for(const s of index.sectors){
  assert.ok(s.topSurfaceIds.length>0);
  for(const id of s.topSurfaceIds){
   const r=rows.get(id);assert.ok(r, 'missing registry '+id);
   assert.equal(r.assetType,'pbr_surface');assert.equal(r.temporaryApproval,true);
   for(const key of ['baseColor','normal','roughness']){
    const rel=r.pbrMaps?.[key];assert.match(rel,/^map-tiles\/terrain-pbr\/[\w./-]+\.(png|webp)$/);
    assert.ok(fs.statSync(new URL('../'+rel,import.meta.url)).size>0,rel);
   }
  }
 }
 assert.deepEqual([...index.missing].sort(),['DEV2_SURFACE_BRIDGE_V1','DEV2_SURFACE_STREAM_V1']);
});
test('source texture manifest and semantic mapping have no missing references',()=>{
 assert.equal(manifest.materials.length,9);
 for(const [semantic,r] of Object.entries(req.requirements)){
  assert.equal(r.semanticId,semantic);
  if(r.kind==='pbr_surface')assert.ok(registry.items.some(x=>x.id===r.plannedAssetId&&x.assetType==='pbr_surface'),semantic);
 }
});
