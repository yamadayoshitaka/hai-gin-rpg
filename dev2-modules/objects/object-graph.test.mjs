import test from 'node:test';
import assert from 'node:assert/strict';
import {buildObjectGraph,mapPreviewObjects} from './object-graph.mjs';
const item={id:'CHAIR_001',status:'candidate',activeRevision:null};
const graph=(s,files=[])=>buildObjectGraph({items:[item]},{files},s?{CHAIR_001:s}:{});
test('object ID resolves preview but cannot silently approve',()=>{
 const g=graph(null,[{id:'C1',assetId:'CHAIR_001',role:'registration-structure',path:'generated/CHAIR_001/structure/structure.json'}]);
 assert.equal(g.resolve('CHAIR_001').ok,false);
 assert.equal(g.resolve('CHAIR_001',{allowCandidate:true}).ok,true);
 assert.equal(g.resolve('CHAIR_001',{allowCandidate:true}).object.refs.length,1);
});
test('missing object and orphan references are diagnosed',()=>{
 const g=graph(null,[{id:'F1',assetId:'UNKNOWN',path:'x'}]);
 assert.ok(g.diagnostics.some(d=>d.code==='ORPHAN_ASSET_TRANSFER'));
 assert.equal(g.resolve('UNKNOWN').diagnostics[0].code,'OBJECT_NOT_FOUND');
});
test('missing PART and assembly cycles are diagnosed',()=>{
 const s={objectId:'CHAIR_001',parts:[],rootAssemblyId:'root',assemblies:[{id:'root',children:[{kind:'PART',refId:'missing'},{kind:'ASSY',refId:'root'}]}]};
 const g=graph(s);assert.ok(g.diagnostics.some(d=>d.code==='MISSING_PART'));assert.ok(g.diagnostics.some(d=>d.code==='ASSY_CYCLE'));
});
test('duplicate object and transfer IDs are diagnosed',()=>{
 const g=buildObjectGraph({items:[item,item]},{files:[{id:'X',assetId:'CHAIR_001'},{id:'X',assetId:'CHAIR_001'}]});
 assert.ok(g.diagnostics.some(d=>d.code==='DUPLICATE_ID'));
 assert.ok(g.diagnostics.some(d=>d.code==='DUPLICATE_FILE_ID'));
});

test('model, material, collision and physics bind to object root',()=>{
 const data={...item,candidateModel:'generated/CHAIR_001/candidate.glb',viewerMaterialId:'WOOD_DARK_OAK',physics:{bodyType:'static'},collision:{type:'box'},profileRefs:{audio:'material:wood',environment:'indoor'}};
 const g=buildObjectGraph({items:[data]},{files:[]});
 const node=g.resolve('CHAIR_001',{allowCandidate:true}).object;
 assert.equal(node.bindings.model.candidate,'generated/CHAIR_001/candidate.glb');
 assert.equal(node.bindings.material.viewerMaterialId,'WOOD_DARK_OAK');
 assert.equal(node.bindings.physics.bodyType,'static');
 assert.equal(node.bindings.collision.type,'box');
 assert.equal(node.bindings.audio.profile,'material:wood');
 assert.equal(node.bindings.environment.profile,'indoor');
 assert.equal(g.resolve('CHAIR_001').ok,false);
});

test('active revision alone does not bypass candidate approval',()=>{
 const g=buildObjectGraph({items:[{...item,activeRevision:'old-revision'}]},{files:[]});
 assert.equal(g.resolve('CHAIR_001').ok,false);
 assert.equal(g.resolve('CHAIR_001',{allowCandidate:true}).previewOnly,true);
});

test('candidate map tile is reviewable but cannot enter 2D placement or runtime',()=>{
 const candidate={id:'NATURE_REBUILD_COBBLESTONE',categoryId:'map_tile',status:'candidate',approved:false,active:false,viewerEnabled:true,candidateModel:'unified/engine/candidates/NATURE_REBUILD_COBBLESTONE/near.glb',activeRevision:null,surface:{repoPath:'unified/engine/candidates/NATURE_REBUILD_COBBLESTONE/near.glb'}};
 const registry={items:[candidate]};
 const g=buildObjectGraph(registry,{files:[]});
 assert.equal(g.resolve(candidate.id,{allowCandidate:true}).ok,true);
 assert.equal(g.resolve(candidate.id,{allowCandidate:true}).previewOnly,true);
 assert.equal(g.resolve(candidate.id).ok,false);
 assert.equal(mapPreviewObjects(registry).has(candidate.id),false);
});
test('approved active map tile can be placed; disabled and retired ones cannot',()=>{
 const approved={id:'NATURE_REBUILD_GRASSLAND',categoryId:'map_tile',status:'approved',approved:true,active:true,activeRevision:'verified-revision',surface:{repoPath:'unified/engine/nature/approved/grassland.glb'}};
 assert.equal(mapPreviewObjects({items:[approved]}).has(approved.id),true);
 for(const change of [{approved:false},{active:false},{status:'candidate'},{status:'retired'},{status:'deleted'}]){
  assert.equal(mapPreviewObjects({items:[{...approved,...change}]}).has(approved.id),false,JSON.stringify(change));
 }
});
