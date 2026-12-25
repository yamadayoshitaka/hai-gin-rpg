import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mapPreviewObjects,buildObjectGraph,isPhotorealisticApproved} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';
const reviewedQuality={photorealistic:true,geometry:true,pbrMaterials:true,seams:true,mobilePerformance:true,evidence:'individual-viewer-review/example'};
const layout=JSON.parse(readFileSync(new URL('./erindor-field.json',import.meta.url),'utf8'));
const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url),'utf8'));
test('reset map is empty and old construction plan is gone',()=>{
 assert.deepEqual(layout.placements,[]);
 assert.equal(layout.constructionPlan,undefined);
});
test('registered active generated models remain resolvable; inactive candidates are preview-only',()=>{
 const graph=buildObjectGraph(registry,{files:[]});
 const rows=registry.items.filter(x=>x.id.startsWith('NATURE_REBUILD_'));
 const active=rows.filter(x=>x.active!==false);
 const revisions=rows.filter(x=>x.id.endsWith('_REVISION'));
 assert(active.length>0);
 assert(revisions.length>0);
 assert(rows.length>=active.length+revisions.filter(x=>x.active===false).length);
 for(const row of active)assert.equal(graph.resolve(row.id).ok,true,row.id);
 for(const row of revisions.filter(x=>x.active===false)){
  assert.equal(row.active,false,row.id);
  assert.equal(graph.resolve(row.id).ok,false,row.id);
  assert.equal(graph.resolve(row.id,{allowCandidate:true}).ok,true,row.id);
  assert.equal(mapPreviewObjects(registry).has(row.id),false,row.id);
 }
});
test('unreviewed map tiles remain registered but cannot be placed',()=>{
 const placeable=mapPreviewObjects(registry);
 for(const row of registry.items.filter(x=>x.categoryId==='map_tile'&&!isPhotorealisticApproved(x)))
  assert.equal(placeable.has(row.id),false,row.id);
});

test('retired originals are absent; photoreal replacements stay blocked pending review',()=>{
 const retired=['NATURE_REBUILD_GRASSLAND','NATURE_REBUILD_ROAD','NATURE_REBUILD_ROCK','NATURE_REBUILD_SAND','NATURE_REBUILD_RIVER','NATURE_REBUILD_FLOWERMEADOW','NATURE_REBUILD_GRASS','NATURE_REBUILD_FORESTFLOOR','NATURE_REBUILD_SHRUB','NATURE_TREE_BROADLEAF_001','NATURE_TREE_CONIFER_001'];
 for(const id of retired)assert.equal(registry.items.some(x=>x.id===id),false,id);
 const replacements=registry.items.filter(x=>x.revisionOfRetiredId||x.id.startsWith('NATURE_TREE_VOLUMETRIC_'));
 assert.equal(replacements.length,11);
 for(const x of replacements){
  assert.equal(x.status,'candidate',x.id);
  assert.equal(mapPreviewObjects(registry).has(x.id),false,x.id);
 }
});
test('photoreal quality evidence is necessary but not sufficient for unapproved candidates',()=>{
 const candidate=registry.items.find(x=>x.id==='NATURE_REBUILD_GRASSLAND_REVISION');
 assert(candidate);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{photorealistic:true}}),false);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{...reviewedQuality,evidence:''}}),false);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{...reviewedQuality,seams:false}}),false);
 assert.equal(mapPreviewObjects({...registry,items:registry.items.map(x=>x.id===candidate.id?{...x,qualityReview:reviewedQuality}:x)}).has(candidate.id),false);
});
