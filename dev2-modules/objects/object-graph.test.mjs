import test from 'node:test';
import assert from 'node:assert/strict';
import {buildObjectGraph,mapPreviewObjects} from './object-graph.mjs';
const row=(id,status='candidate',active=true)=>({id,categoryId:'map_tile',status,active,candidateModel:'unified/engine/candidates/'+id+'/near.glb'});
test('registered candidate resolves without approval',()=>{
 const g=buildObjectGraph({items:[row('TILE')]},{files:[]});
 assert.equal(g.resolve('TILE').ok,true);
 assert.equal(g.resolve('TILE',{allowCandidate:true}).ok,true);
});
test('deleted, disabled and inactive assets cannot resolve or be placed',()=>{
 for(const x of [row('TILE','deleted'),row('TILE','disabled'),row('TILE','retired'),row('TILE','candidate',false)]){
  const g=buildObjectGraph({items:[x]},{files:[]});
  assert.equal(g.resolve('TILE').ok,false);
  assert.equal(mapPreviewObjects({items:[x]}).has('TILE'),false);
 }
});
test('candidate remains inspectable but cannot be placed without evidenced photoreal quality review',()=>{
 assert.equal(mapPreviewObjects({items:[row('TILE')]}).has('TILE'),false);
 const reviewed={...row('TILE'),qualityReview:{photorealistic:true,geometry:true,pbrMaterials:true,seams:true,mobilePerformance:true,evidence:'test-fixture-only'}};
 assert.equal(mapPreviewObjects({items:[reviewed]}).has('TILE'),false,'candidate remains non-placeable even with quality flags');
 const approved={...reviewed,status:'approved',approved:true};
 assert.equal(mapPreviewObjects({items:[approved]}).get('TILE').model,'unified/engine/candidates/TILE/near.glb');
});
test('missing object, orphan transfer, duplicate IDs and cycles are diagnosed',()=>{
 const g=buildObjectGraph({items:[row('TILE'),row('TILE')]},{files:[{id:'F',assetId:'MISSING'}]});
 assert(g.diagnostics.some(x=>x.code==='DUPLICATE_ID'));
 assert(g.diagnostics.some(x=>x.code==='ORPHAN_ASSET_TRANSFER'));
 assert.equal(g.resolve('MISSING').ok,false);
 const cycle=buildObjectGraph({items:[row('TILE')]},{files:[]},{TILE:{rootAssemblyId:'root',assemblies:[{id:'root',children:[{kind:'ASSY',refId:'root'}]}]}});
 assert(cycle.diagnostics.some(x=>x.code==='ASSY_CYCLE'));
});

test('inactive registered candidate is viewable only in explicit individual preview, not 2D placement',()=>{
 const item={...row('NATURE_REBUILD_GRASSLAND_REVISION','candidate',false),viewerEnabled:true};
 const graph=buildObjectGraph({items:[item]},{files:[]});
 assert.equal(graph.resolve(item.id).ok,false);
 assert.equal(graph.resolve(item.id,{allowCandidate:true}).ok,true);
 assert.equal(mapPreviewObjects({items:[item]}).has(item.id),false);
 const forbidden={...item,status:'deleted'};
 assert.equal(buildObjectGraph({items:[forbidden]},{files:[]}).resolve(item.id,{allowCandidate:true}).ok,false);
});
