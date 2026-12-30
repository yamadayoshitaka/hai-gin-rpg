import test from 'node:test';
import assert from 'node:assert/strict';
import {createBaseFractureRuntime} from '../dev2/objects/map-tiles/common-terrain-base/base-fracture-runtime.mjs';
import {createLayer3ContactRuntime} from '../dev2/objects/map-tiles/common-terrain-base/layer3-contact-runtime.mjs';
test('verified fracture removes only its own collider once',()=>{
 const contact=createLayer3ContactRuntime();
 const a={baseId:'base',placementId:'a',componentId:'trunk',materialId:'wood'},b={...a,placementId:'b'};
 contact.register(0,0,1,a);contact.register(10,0,1,b);
 const runtime=createBaseFractureRuntime({contact,resolveMaterial:()=>({physics:{fracture:{status:'verified',damageThresholdJ:100}}}),validateEffects:()=>true});
 assert.equal(runtime.impact(a,50).removedColliders,0);
 assert.equal(runtime.impact(a,50).removedColliders,1);
 assert.equal(runtime.impact(a,50).removedColliders,0);
 assert.equal(contact.sweep(2,0,0,0).x,0);
 assert.ok(contact.sweep(12,0,10,0).x>=11.35-1e-8);
});

test('verified material attack removes only targeted layer-3 contact',()=>{
 const contact=createLayer3ContactRuntime();
 const a={baseId:'base',placementId:'a',componentId:'rail',materialId:'wood'};
 const b={...a,placementId:'b'};
 contact.register(0,0,1,a);contact.register(10,0,1,b);
 const runtime=createBaseFractureRuntime({
  contact,
  resolveMaterial:()=>({physics:{fracture:{status:'verified',damageThresholdJ:12}}}),
  validateEffects:()=>true
 });
 assert.equal(runtime.attack(a,{energyJ:12,actionId:'unknown',verifiedActionIds:['strike']}).status,'action_unverified');
 assert.ok(contact.sweep(2,0,0,0).x>=1.35-1e-8);
 assert.equal(runtime.attack(a,{energyJ:12,actionId:'strike',verifiedActionIds:['strike']}).removedColliders,1);
 assert.equal(contact.sweep(2,0,0,0).x,0);
 assert.ok(contact.sweep(12,0,10,0).x>=11.35-1e-8);
});

test('forward attack resolves registered nearest component and preserves other placement',()=>{
 const contact=createLayer3ContactRuntime();
 const near={baseId:'terrain',placementId:'guardrail-a',componentId:'rail',materialId:'WOOD'};
 const far={...near,placementId:'guardrail-b'};
 contact.register(2,0,.35,near);
 contact.register(5,0,.35,far);
 const target=contact.nearestAttackTarget(0,0,1,0,3);
 assert.deepEqual(target?.identity,near);
 const runtime=createBaseFractureRuntime({
  contact,
  resolveMaterial:()=>({physics:{fracture:{status:'verified',damageThresholdJ:5}}}),
  validateEffects:()=>true
 });
 assert.equal(runtime.attack(target.identity,{energyJ:5,actionId:'strike',verifiedActionIds:['strike']}).removedColliders,1);
 assert.equal(contact.nearestAttackTarget(0,0,1,0,3),null);
 assert.deepEqual(contact.nearestAttackTarget(3,0,1,0,3)?.identity,far);
});
