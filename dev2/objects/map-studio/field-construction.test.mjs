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

test('central registry GLBs compile from authored 2D terrain and tree placements into 3D instances',()=>{
 const reviewed={...registry,items:registry.items.map(row=>['NATURE_REBUILD_GRASSLAND','NATURE_TREE_BROADLEAF_001'].includes(row.id)?{...row,qualityReview:reviewedQuality}:row)};
 const assets=mapPreviewObjects(reviewed);
 const source=[{assetId:'NATURE_REBUILD_GRASSLAND',x:0,z:0,height:0,rotation:0,layer:0},{assetId:'NATURE_TREE_BROADLEAF_001',x:0,z:0,height:0,rotation:0,layer:1}];
 const compiled=compilePlacements(source,assets,{width:2,height:2,cellSizeM:4});
 assert.deepEqual(compiled.diagnostics,[]);
 assert.equal(compiled.sourcePlacements.length,2);
 assert.deepEqual(compiled.sourcePlacements.map(x=>x.assetId),source.map(x=>x.assetId));
 for(const row of source){assert.equal(typeof compiled.models[row.assetId],'string');assert.match(compiled.models[row.assetId],/\.glb$/);}
 assert(compiled.instances.some(x=>x.assetId==='NATURE_REBUILD_GRASSLAND'));
 assert(compiled.instances.some(x=>x.assetId==='NATURE_TREE_BROADLEAF_001'));
 assert.equal(compiled.walkCells[0].tile,'NATURE_REBUILD_GRASSLAND');
});

test('quality gate never accepts an unreviewed tile by default',()=>{
 const original=mapPreviewObjects(registry);
 const candidate=registry.items.find(x=>x.id==='NATURE_REBUILD_GRASSLAND');
 assert.equal(original.has(candidate.id),false);
 const reviewed={...registry,items:registry.items.map(x=>x.id===candidate.id?{...x,qualityReview:reviewedQuality}:x)};
 assert.equal(mapPreviewObjects(reviewed).has(candidate.id),true);
});

test('photorealism cannot pass with a lone boolean or missing review evidence',()=>{
 const item=registry.items.find(x=>x.id==='NATURE_REBUILD_GRASSLAND');
 assert.equal(isPhotorealisticApproved({...item,qualityReview:{photorealistic:true}}),false);
 assert.equal(isPhotorealisticApproved({...item,qualityReview:{...reviewedQuality,evidence:''}}),false);
 assert.equal(isPhotorealisticApproved({...item,qualityReview:{...reviewedQuality,seams:false}}),false);
 assert.equal(isPhotorealisticApproved({...item,qualityReview:reviewedQuality}),true);
});
