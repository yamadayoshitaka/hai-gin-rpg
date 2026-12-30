import assert from 'node:assert/strict';
import {createBaseFractureRuntime} from './base-fracture-runtime.mjs';
const id={baseId:'B',placementId:'P',componentId:'rail',materialId:'WOOD'};
let removed=0;
const runtime=createBaseFractureRuntime({
 resolveMaterial:()=>({physics:{fracture:{damageThresholdJ:10,status:'verified'}}}),
 validateEffects:()=>true,
 contact:{removeComponent:identity=>{assert.equal(identity.baseId,id.baseId);assert.equal(identity.materialId,id.materialId);assert.ok(['rail','post'].includes(identity.componentId));assert.ok(['P','P2'].includes(identity.placementId));removed++;return 1;}}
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

// Impact and verified action must share damage on the same material component.
const second={...id,componentId:'post'};
assert.equal(runtime.impact(second,3).status,'damaged');
assert.equal(runtime.attack(second,{energyJ:7,actionId:'STRIKE',verifiedActionIds:['STRIKE']}).status,'fractured');
assert.equal(removed,2);
// Never remove collision for provisional or unverified material definitions.
let unsafeRemoval=0;
const unverified=createBaseFractureRuntime({
 resolveMaterial:()=>({physics:{fracture:{damageThresholdJ:1,status:'candidate'}}}),
 validateEffects:()=>true,
 contact:{removeComponent:()=>{unsafeRemoval++;return 1;}}
});
assert.equal(unverified.attack(id,{energyJ:100,actionId:'STRIKE',verifiedActionIds:['STRIKE']}).status,'unverified');
assert.equal(unsafeRemoval,0);
assert.throws(()=>runtime.impact(id,-1),/Invalid impact energy/);

// Independent placements of the same material must never share damage state.
const separate={...id,placementId:'P2'};
assert.equal(runtime.attack(separate,{energyJ:9,actionId:'STRIKE',verifiedActionIds:['STRIKE']}).status,'damaged');
assert.equal(runtime.get(separate).damageJ,9);
assert.equal(runtime.get(id).fractured,true);
assert.equal(runtime.attack(separate,{energyJ:1,actionId:'STRIKE',verifiedActionIds:['STRIKE']}).status,'fractured');
assert.equal(removed,3);
// A verified action alone is insufficient when the effects gate is unverified.
const noEffects=createBaseFractureRuntime({
 resolveMaterial:()=>({physics:{fracture:{damageThresholdJ:1,status:'verified'}}}),
 validateEffects:()=>false,
 contact:{removeComponent:()=>{unsafeRemoval++;return 1;}}
});
assert.equal(noEffects.attack(id,{energyJ:100,actionId:'STRIKE',verifiedActionIds:['STRIKE']}).status,'unverified');
assert.equal(unsafeRemoval,0);

console.log('Material action verification, accumulated damage and collider removal PASS');
