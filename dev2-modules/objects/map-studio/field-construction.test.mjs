import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mapPreviewObjects,buildObjectGraph} from '../object-graph.mjs';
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
