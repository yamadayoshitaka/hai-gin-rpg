import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {geographicCells,planStatus,materializeField} from './field-construction.mjs';
import {mapPreviewObjects} from '../object-graph.mjs';
const layout=JSON.parse(readFileSync(new URL('./erindor-field.json',import.meta.url),'utf8'));
const registry=JSON.parse(readFileSync(new URL('../registry.json',import.meta.url),'utf8'));
test('single geographic plan covers exactly 480m by 360m, deterministic cells and matching land corners',()=>{
 const a=geographicCells(layout),b=geographicCells(layout);
 assert.deepEqual(a,b);assert.equal(a.ground.length,layout.width*layout.height);
 assert.equal(new Set(a.ground.map(p=>p.x+','+p.z)).size,a.ground.length);
 for(const p of a.ground){
  assert(!('assetId' in p));
  if(p.x<layout.width-1){
   const q=a.ground[p.z*layout.width+p.x+1];
   assert(Math.abs(p.height+p.cornerOffsetsM[1]-q.height-q.cornerOffsetsM[0])<.002);
   assert(Math.abs(p.height+p.cornerOffsetsM[3]-q.height-q.cornerOffsetsM[2])<.002);
  }
 }
 const river=a.ground.filter(p=>p.role==='river');assert.equal(river.length,layout.height);
 assert(river.every((p,i)=>!i||p.height<river[i-1].height));
 assert(a.props.every(p=>!['river','sand','road'].includes(a.ground[p.z*layout.width+p.x].role)));
});
test('current real master never resolves an unapproved or removed object to a placement',()=>{
 const p=planStatus(layout,registry),approved=mapPreviewObjects(registry);
 assert([...p.resolution.values()].every(id=>approved.has(id)));
 if(p.missing.length||p.ambiguous.length)assert.throws(()=>materializeField(layout,registry),/配置生成禁止/);
});
test('missing or ambiguous semantics fail closed; no output file or substitute IDs',()=>{
 const none={items:[]};assert.throws(()=>materializeField(layout,none),/配置生成禁止/);
 const row={id:'fixture-1',categoryId:'map_tile',assetType:'terrain_surface',generationRecipeKey:'grassland',status:'approved',active:true,approved:true,surface:{repoPath:'generated/example.glb'},collision:{type:'mesh',walkable:true}};
 const ambiguous={items:[row,{...row,id:'fixture-2'}]};
 assert(planStatus(layout,ambiguous).ambiguous.includes('grassland'));
 assert.throws(()=>materializeField(layout,ambiguous),/重複=grassland/);
});
test('synthetic approved master alone materializes and compiles all planned placements without persisted fixtures',()=>{
 // This in-memory fixture tests structure only; it does not approve or register any real candidate.
 const roles=Object.keys(planStatus(layout,{items:[]}).counts);
 const props=new Set(['rock','shrub','grass','broadleaf_tree','conifer_tree']);
 const items=roles.map((role,i)=>({id:'fixture-'+i,categoryId:'map_tile',assetType:props.has(role)?'vegetation':'terrain_surface',generationRecipeKey:role,status:'approved',active:true,approved:true,surface:{repoPath:'generated/fixture-'+i+'.glb'},collision:{type:props.has(role)?'static_obstacle':'mesh',walkable:role!=='river'&&!props.has(role)},...(role==='river'?{materialCandidateRequirements:{surfaceType:'water'}}:{})}));
 const before=JSON.stringify(layout);
 const result=materializeField(layout,{items});
 const p=planStatus(layout,{items});
 assert.equal(result.placements.length,p.groundCount+p.propCount);
 assert(result.placements.every(x=>items.some(r=>r.id===x.assetId)));
 assert.equal(JSON.stringify(layout),before); // no mutation of canonical original
});
