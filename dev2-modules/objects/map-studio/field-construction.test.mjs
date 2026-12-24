import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mapPreviewObjects,buildObjectGraph} from '../object-graph.mjs';
const layout=JSON.parse(readFileSync(new URL('./erindor-field.json',import.meta.url),'utf8'));
const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url),'utf8'));
test('user-requested map reset has no placements and no retained construction plan',()=>{
 assert.deepEqual(layout.placements,[]);
 assert.equal(layout.constructionPlan,undefined);
 assert.equal(layout.constructionStatus,'cleared-awaiting-individual-3d-review');
});
test('clearing the map does not remove standalone registered GLB previews',()=>{
 const graph=buildObjectGraph(registry,{files:[]});
 for(const row of registry.items.filter(x=>x.id.startsWith('NATURE_REBUILD_'))){
  assert(graph.resolve(row.id,{allowCandidate:true}).ok,row.id);
  assert(row.status==='candidate'||row.status==='approved');
 }
});
test('candidate map tiles are not placeable even when standalone 3D preview is allowed',()=>{
 const placeable=mapPreviewObjects(registry);
 for(const row of registry.items.filter(x=>x.id.startsWith('NATURE_REBUILD_')&&x.status==='candidate')){
  assert.equal(placeable.has(row.id),false,row.id);
  assert.equal(row.viewerEnabled,true,row.id);
 }
});
