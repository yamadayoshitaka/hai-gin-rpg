import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mapPreviewObjects,buildObjectGraph,isPhotorealisticApproved} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';
const reviewedQuality={photorealistic:true,geometry:true,pbrMaterials:true,seams:true,mobilePerformance:true,evidence:'individual-viewer-review/example'};
const layout=JSON.parse(readFileSync(new URL('./erindor-field.json',import.meta.url),'utf8'));
const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url),'utf8'));
test('Erindor sector root deliberately excludes retired flat placements',()=>{
 assert.equal(layout.constructionPlan,undefined);
 assert.equal(layout.width,120); assert.equal(layout.height,90); assert.equal(layout.cellSizeM,4);
 assert.equal(layout.landSectorCount,30); assert.equal(layout.legacyPlacementsRemoved,5770);
 assert.deepEqual(layout.placements,[]);
 assert.equal(layout.landSectorModule,'land30-sectors.mjs');
});
test('all 30 legacy sector drafts resolve registered terrain',async()=>{
 const {sectorIds,createLandSector,assertLand30}=await import('./land30-sectors.mjs');
 const assets=mapPreviewObjects(registry);
 assert.equal(new Set(sectorIds).size,30);
 for(const id of sectorIds){
  const rows=createLandSector(id,assets); assertLand30(rows,assets);
  const ground=rows.filter(p=>p.layer===0);
  assert.equal(ground.length,10800);
  assert.equal(new Set(ground.map(p=>p.x+','+p.z)).size,10800);
 }
});
test('candidate models remain visible for individual review, never placeable',()=>{
 const graph=buildObjectGraph(registry,{files:[]});
 const revisions=registry.items.filter(x=>x.revisionOfRetiredId);
 assert(revisions.length>0);
 for(const row of revisions){
  assert.equal(row.active,false,row.id);
  assert.equal(graph.resolve(row.id).ok,false,row.id);
  assert.equal(graph.resolve(row.id,{allowCandidate:true}).ok,true,row.id);
  assert.equal(mapPreviewObjects(registry).has(row.id),row.temporaryApproval===true,row.id);
 }
});
test('unreviewed map tiles remain registered but cannot be placed',()=>{
 const placeable=mapPreviewObjects(registry);
 for(const row of registry.items.filter(x=>x.categoryId==='map_tile'&&!isPhotorealisticApproved(x)))
  assert.equal(placeable.has(row.id),row.temporaryApproval===true,row.id);
});

test('retired originals are absent; photoreal replacements stay blocked pending review',()=>{
 const retired=['NATURE_REBUILD_GRASSLAND','NATURE_REBUILD_ROAD','NATURE_REBUILD_ROCK','NATURE_REBUILD_SAND','NATURE_REBUILD_RIVER','NATURE_REBUILD_FLOWERMEADOW','NATURE_REBUILD_GRASS','NATURE_REBUILD_FORESTFLOOR','NATURE_REBUILD_SHRUB','NATURE_TREE_BROADLEAF_001','NATURE_TREE_CONIFER_001'];
 for(const id of retired)assert.equal(registry.items.some(x=>x.id===id),false,id);
 const replacements=registry.items.filter(x=>x.revisionOfRetiredId||x.id.startsWith('NATURE_TREE_VOLUMETRIC_'));
 assert(replacements.length>0);
 for(const x of replacements){
  assert.equal(x.status,'candidate',x.id);
  assert.equal(mapPreviewObjects(registry).has(x.id),x.temporaryApproval===true,x.id);
 }
});
test('photoreal quality evidence is necessary but not sufficient for unapproved candidates',()=>{
 const source=registry.items.find(x=>x.categoryId==='map_tile'&&x.status==='candidate');
 assert(source);
 // Exercise approval states in an isolated fixture, never mutate the real registry.
 const candidate={...source,temporaryApproval:false,approved:false};
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{photorealistic:true}}),false);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{...reviewedQuality,evidence:''}}),false);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{...reviewedQuality,seams:false}}),false);
 assert.equal(mapPreviewObjects({...registry,items:registry.items.map(x=>x.id===candidate.id?{...candidate,qualityReview:reviewedQuality}:x)}).has(candidate.id),false);
});
