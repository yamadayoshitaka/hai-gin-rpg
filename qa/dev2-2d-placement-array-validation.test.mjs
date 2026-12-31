import test from 'node:test';
import assert from 'node:assert/strict';
import {assertCanonical} from '../dev2/objects/base-save-transaction.mjs';
const world=()=>({schemaVersion:'terrain-layer-stack-v3',basePlacements:Array.from({length:800},(_,i)=>({sectorId:'s'+i,basePlacementId:'b'+i,geometry:{gridIndex:[i,0],sizeM:[64,64]},baseDefinitionId:'base',layerStack:[{layer:1},{layer:2},{layer:3,enabled:true}],surfaceObjectPlacements:[]}))});
const registry={items:[{id:'base'}]},sectors={sectors:Array.from({length:800},(_,i)=>({id:'s'+i}))};
test('canonical validation rejects null and malformed third-layer placements',()=>{
 for(const value of [null,{},'bad']){
  const w=world();w.basePlacements[0].surfaceObjectPlacements=value===null?[null]:value;
  assert.throws(()=>assertCanonical(w,registry,sectors,{}),/第3層配置配列不正|第3層ID不正/);
 }
});
