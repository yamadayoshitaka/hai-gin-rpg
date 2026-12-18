import test from 'node:test';
import assert from 'node:assert/strict';
import {validateOptimizationProfile,createOptimizationProfileRegistry} from '../src/optimization-profile.mjs';
// Synthetic fixture only; not a production master.
const fixture=()=>({id:'test-tree',category:'tree',chunkSizeM:30,loadRadiusM:30,retainRadiusM:60,maxInstances:100,cacheEntries:20,priority:1,collisionPolicy:'test',lod:[{id:'near',enterM:0,exitM:15,assetRef:'test-near'},{id:'far',enterM:15,exitM:40,assetRef:'test-far'}]});
test('valid profile is immutable and independent of input',()=>{const input=fixture(),p=validateOptimizationProfile(input);input.lod[0].exitM=99;assert.equal(p.lod[0].exitM,15);assert.ok(Object.isFrozen(p)&&Object.isFrozen(p.lod)&&Object.isFrozen(p.lod[0]));});
for(const [key,value] of [['category','unknown'],['chunkSizeM',0],['loadRadiusM',NaN],['retainRadiusM',1],['maxInstances',1.5],['cacheEntries',-1],['priority',Infinity],['collisionPolicy',''],['lod',[]]])test('reject '+key,()=>assert.throws(()=>validateOptimizationProfile({...fixture(),[key]:value})));
test('reject duplicate LOD IDs',()=>{const p=fixture();p.lod[1].id=p.lod[0].id;assert.throws(()=>validateOptimizationProfile(p));});
test('reject inverted LOD distances',()=>{const p=fixture();p.lod[1].exitM=1;assert.throws(()=>validateOptimizationProfile(p));});
test('registry rejects duplicate profile',()=>{const r=createOptimizationProfileRegistry(),p=r.registerProfile(fixture());assert.equal(r.get(p.id),p);assert.ok(r.has(p.id));assert.throws(()=>r.registerProfile(fixture()));});
