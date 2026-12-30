import test from 'node:test';
import assert from 'node:assert/strict';
import {createMaterialDamageRuntime} from '../dev2/objects/map-tiles/common-terrain-base/material-damage-runtime.mjs';
const id=(placementId,materialId='wood')=>({baseId:'base',placementId,componentId:'trunk',materialId});
const runtime=threshold=>createMaterialDamageRuntime({resolveMaterial:()=>({physics:{fracture:{damageThresholdJ:threshold}}})});
test('damage accumulates only on the exact component',()=>{
 const r=runtime(100);
 assert.equal(r.impact(id('a'),60).fractured,false);
 assert.equal(r.impact(id('a'),40).fractured,true);
 assert.equal(r.get(id('b')).damageJ,0);
 assert.equal(r.get(id('a','metal')).damageJ,0);
 assert.equal(r.impact(id('a'),20).status,'already_fractured');
});
test('missing threshold cannot fracture',()=>assert.equal(runtime(null).impact(id('a'),10000).status,'unconfigured'));
test('invalid energy and identity rejected',()=>{
 const r=runtime(100);
 assert.throws(()=>r.impact(id('a'),-1));
 assert.throws(()=>r.impact({},1));
});
