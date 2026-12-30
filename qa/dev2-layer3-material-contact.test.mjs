import test from 'node:test';
import assert from 'node:assert/strict';
import {createLayer3ContactRuntime} from '../dev2/objects/map-tiles/common-terrain-base/layer3-contact-runtime.mjs';
const item={id:'tree',placementReady:true,dimensions:{trunk_diameter_m:1}};
const id=(placementId,materialId='wood')=>({baseId:'base',placementId,componentId:'trunk',materialId});
test('registered tree diameter and scale affect contact',()=>{
 const r=createLayer3ContactRuntime();
 r.registerTree({item,x:0,z:0,scale:2,identity:id('a')});
 const p=r.sweep(2,0,0,0);
 assert.ok(Math.hypot(p.x,p.z)>=1.35-1e-8);
});
test('removal is isolated by component and material identity',()=>{
 const r=createLayer3ContactRuntime();
 r.registerTree({item,x:0,z:0,scale:1,identity:id('a')});
 r.registerTree({item,x:10,z:0,scale:1,identity:id('b')});
 assert.equal(r.removeComponent(id('a','metal')),0);
 assert.equal(r.removeComponent(id('a')),1);
 assert.deepEqual(r.sweep(2,0,0,0),{x:0,z:0});
 assert.ok(Math.abs(r.sweep(12,0,10,0).x-10)>=.85-1e-8);
});
test('missing registered dimensions rejected',()=>{
 assert.throws(()=>createLayer3ContactRuntime().registerTree({item:{id:'x'},x:0,z:0,scale:1}));
});

test('large registered collider is found beyond adjacent grid cells',()=>{
 const r=createLayer3ContactRuntime();
 r.registerTree({item,x:0,z:0,scale:60,identity:id('large')});
 const p=r.sweep(31,0,25,0);
 assert.ok(Math.hypot(p.x,p.z)>=30.35-1e-8);
});

test('invalid component identity rejected and registered identity immutable',()=>{
 const r=createLayer3ContactRuntime();
 assert.throws(()=>r.registerTree({item,x:0,z:0,scale:1,identity:{placementId:'a'}}));
 const identity=id('a');
 r.registerTree({item,x:0,z:0,scale:1,identity});
 identity.placementId='b';
 assert.equal(r.removeComponent(id('b')),0);
 assert.equal(r.removeComponent(id('a')),1);
});
