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
