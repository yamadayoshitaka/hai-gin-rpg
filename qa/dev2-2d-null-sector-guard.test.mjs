import test from 'node:test';
import assert from 'node:assert/strict';
import {assertCanonical} from '../dev2/objects/base-save-transaction.mjs';
test('canonical sector IDs reject null and missing records before map construction',()=>{
 for(const invalid of [null,{}, {id:''}]){
  const sectors={sectors:Array.from({length:800},(_,i)=>i===0?invalid:{id:'sector'+i})};
  const world={schemaVersion:'terrain-layer-stack-v3',basePlacements:Array.from({length:800},()=>({}))};
  assert.throws(()=>assertCanonical(world,{items:[]},sectors,{}),/区画ID不正/);
 }
});
