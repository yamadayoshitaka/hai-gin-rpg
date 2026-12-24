import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mapPreviewObjects,buildObjectGraph} from '../object-graph.mjs';
import {compilePlacements} from './compile.mjs';
const layout=JSON.parse(readFileSync(new URL('./erindor-field.json',import.meta.url),'utf8'));
const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url),'utf8'));
test('reset map is empty and old construction plan is gone',()=>{
 assert.deepEqual(layout.placements,[]);
 assert.equal(layout.constructionPlan,undefined);
});
test('all 19 generated models remain resolvable without approval',()=>{
 const graph=buildObjectGraph(registry,{files:[]});
 const rows=registry.items.filter(x=>x.id.startsWith('NATURE_REBUILD_'));
 assert.equal(rows.length,19);
 for(const row of rows)assert.equal(graph.resolve(row.id).ok,true,row.id);
});
test('all 19 generated GLBs can be selected from central registry',()=>{
 const placeable=mapPreviewObjects(registry);
 for(const row of registry.items.filter(x=>x.id.startsWith('NATURE_REBUILD_')))
  assert.equal(placeable.has(row.id),true,row.id);
});

test('central registry GLBs compile from authored 2D terrain and tree placements into 3D instances',()=>{
 const assets=mapPreviewObjects(registry);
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
