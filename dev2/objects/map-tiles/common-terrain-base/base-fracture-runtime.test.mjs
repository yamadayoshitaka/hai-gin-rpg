import assert from 'node:assert/strict';
import {createBaseFractureRuntime} from './base-fracture-runtime.mjs';
const id={baseId:'B',placementId:'P',componentId:'rail',materialId:'WOOD'};
let removed=0;
const runtime=createBaseFractureRuntime({
 resolveMaterial:()=>({physics:{fracture:{damageThresholdJ:10,status:'verified'}}}),
 validateEffects:()=>true,
 contact:{removeComponent:identity=>{assert.deepEqual(identity,id);removed++;return 1;}}
});
assert.equal(runtime.attack(id,{energyJ:10,actionId:'UNREGISTERED'}).status,'action_unverified');
assert.equal(removed,0);
assert.equal(runtime.attack(id,{energyJ:6,actionId:'STRIKE',verifiedActionIds:['STRIKE']}).status,'damaged');
assert.equal(removed,0);
const result=runtime.attack(id,{energyJ:4,actionId:'STRIKE',verifiedActionIds:['STRIKE']});
assert.equal(result.status,'fractured');
assert.equal(result.removedColliders,1);
assert.equal(removed,1);
assert.equal(runtime.attack(id,{energyJ:2,actionId:'STRIKE',verifiedActionIds:['STRIKE']}).status,'already_fractured');
assert.equal(removed,1);
console.log('Material action verification, accumulated damage and collider removal PASS');
