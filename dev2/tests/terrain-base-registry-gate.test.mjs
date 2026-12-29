import test from 'node:test';
import assert from 'node:assert/strict';
import { validateTerrainBasePlacement } from '../ui/terrain-base-registry-gate.mjs';

const base = {id:'COMMON_TERRAIN_BASE_V2',assetType:'terrain_base',placementRole:'terrain_foundation',placementReady:true,approved:true,temporaryApproval:false,modelAvailability:'verified'};
const placement = {baseDefinitionId:base.id};
test('registered approved terrain base is allowed',()=>{
 assert.equal(validateTerrainBasePlacement({items:[base]},placement).id,base.id);
});
test('unregistered or duplicate IDs are rejected',()=>{
 assert.throws(()=>validateTerrainBasePlacement({items:[]},placement));
 assert.throws(()=>validateTerrainBasePlacement({items:[base,base]},placement));
});
test('candidate base cannot bypass placement readiness',()=>{
 assert.throws(()=>validateTerrainBasePlacement({items:[{...base,placementReady:false}]},placement));
});
test('temporary candidate requires explicit permission',()=>{
 const candidate={...base,approved:false,temporaryApproval:true};
 assert.throws(()=>validateTerrainBasePlacement({items:[candidate]},placement));
 assert.equal(validateTerrainBasePlacement({items:[candidate]},placement,{allowTemporary:true}).id,base.id);
});
test('wrong asset type and missing model are rejected',()=>{
 assert.throws(()=>validateTerrainBasePlacement({items:[{...base,assetType:'vegetation'}]},placement));
 assert.throws(()=>validateTerrainBasePlacement({items:[{...base,modelAvailability:'unknown'}]},placement));
});
