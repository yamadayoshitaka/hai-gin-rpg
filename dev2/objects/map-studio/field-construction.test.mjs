import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mapPreviewObjects,buildObjectGraph,isPhotorealisticApproved} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';
const reviewedQuality={photorealistic:true,geometry:true,pbrMaterials:true,seams:true,mobilePerformance:true,evidence:'individual-viewer-review/example'};
const layout=JSON.parse(readFileSync(new URL('./erindor-field.json',import.meta.url),'utf8'));
const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url),'utf8'));
test('Erindor 2D source uses screenshot GLBs plus trees and walkable grassland',()=>{
 assert.equal(layout.constructionPlan,undefined);
 assert.equal(layout.placements.length,5770);
 const ids=new Set(['PHOTO_PBR_RESEARCH_ROCK_20261226','PHOTO_PBR_RESEARCH_FORESTFLOOR_20261226','NATURE_REBUILD_SHRUB_REVISION','FIELD_GUARDRAIL_HEWN_MODULAR_V2','PHOTO_PBR_RESEARCH_GRASSLAND_20261226','NATURE_TREE_VOLUMETRIC_BROADLEAF_CANDIDATE','NATURE_TREE_VOLUMETRIC_CONIFER_CANDIDATE','NATURE_REBUILD_SNOW','NATURE_REBUILD_WASTELAND','NATURE_REBUILD_MUD','NATURE_REBUILD_COBBLESTONE','NATURE_REBUILD_SHALLOWS','NATURE_REBUILD_ICE','NATURE_REBUILD_FLOWERMEADOW_REVISION','NATURE_REBUILD_SNOWMOUNTAIN','NATURE_REBUILD_WATERFALL','NATURE_REBUILD_RIVER_REVISION','NATURE_REBUILD_LAVA','NATURE_REBUILD_CLIFF','P1_CAVE_ENTRANCE_V1','P1_CLIFF_SLOPE_V1','P1_ROAD_CUT_V1','NATURE_REBUILD_ROAD_REVISION','P1_NATURAL_CAVE_WALL_V1']);
 const byId=new Map(registry.items.map(x=>[x.id,x]));
 const occupied=new Set();
 for(const p of layout.placements){
  const asset=byId.get(p.assetId);
  assert(ids.has(p.assetId)&&asset?.temporaryApproval===true,p.assetId);
  assert(Number.isInteger(p.x)&&p.x>=0&&p.x<layout.width&&Number.isInteger(p.z)&&p.z>=0&&p.z<layout.height);
  const key=p.x+','+p.z+','+p.layer;assert(!occupied.has(key),key);occupied.add(key);
 }
 assert.equal(layout.placements.filter(p=>p.assetId==='FIELD_GUARDRAIL_HEWN_MODULAR_V2').length,52);
});
test('candidate models remain visible for individual review, never placeable',()=>{
 const graph=buildObjectGraph(registry,{files:[]});
 const revisions=registry.items.filter(x=>x.revisionOfRetiredId);
 assert.equal(revisions.length,9);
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
 assert.equal(replacements.length,11);
 for(const x of replacements){
  assert.equal(x.status,'candidate',x.id);
  assert.equal(mapPreviewObjects(registry).has(x.id),x.temporaryApproval===true,x.id);
 }
});
test('photoreal quality evidence is necessary but not sufficient for unapproved candidates',()=>{
 const candidate=registry.items.find(x=>x.id==='NATURE_REBUILD_GRASSLAND_REVISION');
 assert(candidate);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{photorealistic:true}}),false);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{...reviewedQuality,evidence:''}}),false);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{...reviewedQuality,seams:false}}),false);
 assert.equal(mapPreviewObjects({...registry,items:registry.items.map(x=>x.id===candidate.id?{...x,qualityReview:reviewedQuality}:x)}).has(candidate.id),candidate.temporaryApproval===true);
});
