import test from 'node:test';
import assert from 'node:assert/strict';
import {createOptimizationEngine} from '../src/optimization-engine.mjs';
import {createOptimizationChunkIndex} from '../src/optimization-chunk-index.mjs';
function setup(prepare){
 const events=[],index=createOptimizationChunkIndex(30);
 index.upsert({id:'tree',boundsM:[0,0,1,1],revision:1});
 const profile={id:'tree',loadRadiusM:100,retainRadiusM:120,priority:1,lod:[{id:'near',enterM:0,exitM:0,assetRef:'n'},{id:'far',enterM:30,exitM:40,assetRef:'f'}]};
 const engine=createOptimizationEngine({prepare:prepare??(async q=>q.lodId),attach:r=>events.push('attach:'+r),detach:r=>events.push('detach:'+r),release:r=>events.push('release:'+r)});
 return {engine,events,frame:x=>({x,z:0,groups:[{profile,index}]}),tick:()=>engine.tick({maxStarts:2,maxConcurrent:2})};
}
test('bulk plan loads once and retains existing asset until replacement attaches',async()=>{const s=setup();s.engine.update(s.frame(0));await s.tick();s.engine.update(s.frame(0));assert.equal(s.engine.stats().pending,0);s.engine.update(s.frame(50));assert.deepEqual(s.events,['attach:near']);await s.tick();assert.deepEqual(s.events,['attach:near','attach:far','detach:near','release:near']);s.engine.dispose();assert.equal(s.engine.stats().active,0);});
test('leaving range releases active resource',async()=>{const s=setup();s.engine.update(s.frame(0));await s.tick();s.engine.update(s.frame(200));assert.deepEqual(s.events,['attach:near','detach:near','release:near']);});
test('stale asynchronous result is released without attachment',async()=>{let finish;const s=setup(()=>new Promise(resolve=>{finish=resolve;}));s.engine.update(s.frame(0));const job=s.tick();s.engine.update(s.frame(200));finish('near');await job;assert.deepEqual(s.events,['release:near']);assert.equal(s.engine.stats().active,0);});
test('failed prepare can be retried',async()=>{let attempts=0;const s=setup(async()=>{if(++attempts===1)throw Error('fixture failure');return 'near';});s.engine.update(s.frame(0));assert.equal((await s.tick())[0].status,'rejected');s.engine.update(s.frame(0));await s.tick();assert.deepEqual(s.events,['attach:near']);});
