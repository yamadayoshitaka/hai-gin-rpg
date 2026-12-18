import test from 'node:test';
import assert from 'node:assert/strict';
import {createOptimizationCache,createAssetCacheKey} from '../src/optimization-cache.mjs';
import {createOptimizationFrameBudget} from '../src/optimization-frame-budget.mjs';
test('concurrent acquisitions share one load',async()=>{let loads=0;const c=createOptimizationCache({maxEntries:2,dispose:()=>{}});const load=async()=>({value:++loads,bytes:10});const [a,b]=await Promise.all([c.acquire('a',load),c.acquire('a',load)]);assert.equal(loads,1);assert.equal(a.value,b.value);a.release();b.release();assert.equal(c.stats().references,0);c.dispose();});
test('active resources protected and released on capacity pressure',async()=>{const disposed=[],c=createOptimizationCache({maxEntries:1,maxBytes:10,dispose:v=>disposed.push(v)});const a=await c.acquire('a',async()=>({value:'a',bytes:10}));const b=await c.acquire('b',async()=>({value:'b',bytes:10}));assert.equal(c.stats().entries,2);a.release();assert.deepEqual(disposed,['a']);b.release();c.dispose();assert.deepEqual(disposed,['a','b']);});
test('failed load can retry',async()=>{const c=createOptimizationCache({maxEntries:1,dispose:()=>{}});await assert.rejects(c.acquire('a',async()=>{throw Error('failure')}));const a=await c.acquire('a',async()=>({value:1,bytes:1}));assert.equal(a.value,1);a.release();c.dispose();});
test('frame budget limits starts time and upload bytes',()=>{const b=createOptimizationFrameBudget({maxStarts:2,maxWorkMs:3,maxUploadBytes:100});const f=b.beginFrame({frameMs:16,cpuMs:5});assert.ok(f.reserve({estimatedMs:1,uploadBytes:60}));assert.equal(f.reserve({estimatedMs:1,uploadBytes:50}),false);assert.ok(f.reserve({estimatedMs:1,uploadBytes:40}));assert.equal(f.reserve(),false);});
test('overload reduces budget and recovery restores it',()=>{const b=createOptimizationFrameBudget();const hot=b.beginFrame({frameMs:50,cpuMs:30});assert.equal(hot.reserve(),false);assert.ok(hot.stats().scale<1);let cool;for(let i=0;i<100;i++)cool=b.beginFrame({frameMs:10,cpuMs:5});assert.equal(cool.stats().scale,1);});

const keyFields={assetId:'house',revision:'1',lod:'near',assetType:'geometry'};
test('asset cache keys are stable and separate asset variants',()=>{const k=createAssetCacheKey(keyFields);assert.equal(k,createAssetCacheKey({...keyFields,variant:'default'}));for(const field of Object.keys(keyFields))assert.notEqual(k,createAssetCacheKey({...keyFields,[field]:'other'}));assert.notEqual(k,createAssetCacheKey({...keyFields,variant:'other'}));assert.notEqual(createAssetCacheKey({...keyFields,assetId:'a|b',revision:'c'}),createAssetCacheKey({...keyFields,assetId:'a',revision:'b|c'}));});
test('asset cache keys reject invalid fields',()=>{for(const field of [...Object.keys(keyFields),'variant'])for(const value of ['', ' ', null, 1, {}])assert.throws(()=>createAssetCacheKey({...keyFields,[field]:value}),TypeError);for(const field of Object.keys(keyFields)){const fields={...keyFields};delete fields[field];assert.throws(()=>createAssetCacheKey(fields),TypeError);}});

test('sync and async acquisitions share resource and reference count',async()=>{
 const disposed=[],c=createOptimizationCache({maxEntries:1,maxBytes:10,dispose:v=>disposed.push(v)});
 const value={};const a=c.acquireSync('a',()=>({value,bytes:10}));
 const b=await c.acquire('a',()=>{throw Error('duplicate load');});
 assert.equal(a.value,b.value);assert.equal(c.stats().bytes,10);assert.equal(c.stats().references,2);
 a.release();a.release();assert.equal(c.stats().references,1);
 c.dispose();assert.deepEqual(disposed,[]);b.release();assert.deepEqual(disposed,[value]);
});
test('sync acquisition rejects pending async load and reuses completed asset',async()=>{
 const c=createOptimizationCache({maxEntries:1,dispose:()=>{}});
 const pending=c.acquire('a',()=>({value:42,bytes:1}));
 assert.throws(()=>c.acquireSync('a',()=>{throw Error('duplicate load');}),/pending/);
 const a=await pending;const b=c.acquireSync('a',()=>{throw Error('duplicate load');});
 assert.equal(b.value,42);a.release();b.release();c.dispose();
});
test('sync failure permits retry and capacity eviction',()=>{
 const disposed=[],c=createOptimizationCache({maxEntries:1,maxBytes:10,dispose:v=>disposed.push(v)});
 assert.throws(()=>c.acquireSync('a',()=>{throw Error('failure');}),/failure/);
 assert.equal(c.stats().entries,0);
 const a=c.acquireSync('a',()=>({value:'a',bytes:10}));a.release();
 const b=c.acquireSync('b',()=>({value:'b',bytes:10}));
 assert.deepEqual(disposed,['a']);b.release();c.dispose();assert.deepEqual(disposed,['a','b']);
 assert.throws(()=>c.acquireSync('c',()=>({value:'c',bytes:1})),/closed/i);
});

import {createVisualStream} from '../src/world-asset-stream.mjs';
const settleStream=()=>new Promise(resolve=>setImmediate(resolve));
const placement=(url)=>({url,p:{}});
test('visual stream shares templates and releases after last placement',async()=>{
 const loads=[],removed=[],disposed=[];
 const stream=createVisualStream({load:async d=>{loads.push(d.url);return {url:d.url}},instantiate:t=>({template:t}),remove:n=>removed.push(n),dispose:t=>disposed.push(t.url)});
 stream.update(new Map([['a',placement('near')],['b',placement('near')]]));
 await settleStream();assert.deepEqual(loads,['near']);assert.equal(stream.stats().active,2);
 stream.update(new Map([['b',placement('near')]]));assert.equal(removed.length,1);assert.deepEqual(disposed,[]);
 stream.update(new Map());assert.equal(removed.length,2);assert.deepEqual(disposed,['near']);assert.equal(stream.stats().templates,0);stream.close();
});
test('visual stream retains old LOD until replacement is ready',async()=>{
 const removed=[],disposed=[];let finish;
 const stream=createVisualStream({load:d=>d.url==='far'?{url:'far'}:new Promise(resolve=>{finish=resolve}),instantiate:t=>({url:t.url}),remove:n=>removed.push(n.url),dispose:t=>disposed.push(t.url)});
 stream.update(new Map([['a',placement('far')]]));await settleStream();
 stream.update(new Map([['a',placement('near')]]));await settleStream();
 assert.equal(stream.stats().active,1);assert.deepEqual(removed,[]);assert.deepEqual(disposed,[]);
 finish({url:'near'});await settleStream();assert.deepEqual(removed,['far']);assert.deepEqual(disposed,['far']);assert.equal(stream.stats().active,1);
 stream.close();assert.deepEqual(disposed,['far','near']);
});
test('visual stream discards late loads after close',async()=>{
 let finish;const disposed=[];let attached=0;
 const stream=createVisualStream({load:()=>new Promise(resolve=>{finish=resolve}),instantiate:()=>{attached++;return {}},remove:()=>{},dispose:t=>disposed.push(t)});
 stream.update(new Map([['a',placement('near')]]));await settleStream();stream.close();finish('late');await settleStream();
 assert.equal(attached,0);assert.deepEqual(disposed,['late']);assert.equal(stream.stats().templates,0);
});

test('stream byte budget counts shared templates once and protects active assets',async()=>{
 const disposed=[];const stream=createVisualStream({maxBytes:10,load:d=>({url:d.url}),instantiate:t=>({template:t}),remove:()=>{},dispose:t=>disposed.push(t.url)});
 const a={...placement('a'),bytes:8},b={...placement('b'),bytes:7};
 stream.update(new Map([['a1',a],['a2',a],['b',b]]));await settleStream();
 assert.equal(stream.stats().bytes,15);assert.equal(stream.stats().overBudget,true);assert.equal(stream.stats().active,3);assert.deepEqual(disposed,[]);
 stream.update(new Map([['a1',a],['a2',a]]));assert.equal(stream.stats().bytes,8);assert.equal(stream.stats().overBudget,false);assert.deepEqual(disposed,['b']);
 stream.close();assert.equal(stream.stats().bytes,0);
});
test('stream reports unknown asset sizes separately from known zero sizes',async()=>{
 const stream=createVisualStream({load:d=>({url:d.url}),instantiate:t=>({template:t}),remove:()=>{},dispose:()=>{}});
 stream.update(new Map([['a',placement('unknown')],['b',{...placement('zero'),bytes:0}]]));await settleStream();
 assert.equal(stream.stats().unknownSizes,1);assert.equal(stream.stats().bytes,0);
 stream.update(new Map());assert.equal(stream.stats().unknownSizes,0);stream.close();
});
test('stream supports host supplied byte estimator',async()=>{
 const stream=createVisualStream({maxBytes:100,load:()=>({size:32}),estimateBytes:(value,d)=>value.size+d.bytes,instantiate:t=>({template:t}),remove:()=>{},dispose:()=>{}});
 stream.update(new Map([['a',{...placement('a'),bytes:8}]]));await settleStream();
 assert.equal(stream.stats().bytes,40);assert.equal(stream.stats().unknownSizes,0);stream.close();
});

test('budgeted stream defers work until tick and does not pump on async completion',async()=>{
 let loads=0,instances=0;
 const stream=createVisualStream({frameBudget:createOptimizationFrameBudget({maxStarts:1}),load:()=>{loads++;return {}},instantiate:()=>{instances++;return {}},remove:()=>{},dispose:()=>{}});
 stream.update(new Map([['a',placement('a')],['b',placement('b')]]));
 await settleStream();assert.equal(loads,0);
 stream.tick({frameMs:16,cpuMs:20});await settleStream();assert.equal(loads,0);
 stream.tick({frameMs:16,cpuMs:2});await settleStream();assert.equal(loads,1);assert.equal(instances,0);
 stream.tick({frameMs:16,cpuMs:2});await settleStream();assert.equal(instances,1);assert.equal(loads,1);
 stream.tick({frameMs:16,cpuMs:2});await settleStream();assert.equal(loads,2);assert.equal(instances,1);
 stream.tick({frameMs:16,cpuMs:2});assert.equal(instances,2);stream.close();
});
test('budgeted stream retains old LOD while replacement instantiation is deferred',async()=>{
 const removed=[];const stream=createVisualStream({frameBudget:createOptimizationFrameBudget({maxStarts:1}),load:d=>({url:d.url}),instantiate:t=>({url:t.url}),remove:n=>removed.push(n.url),dispose:()=>{}});
 const cool={frameMs:16,cpuMs:2};
 stream.update(new Map([['a',placement('far')]]));stream.tick(cool);await settleStream();stream.tick(cool);
 stream.update(new Map([['a',placement('near')]]));stream.tick(cool);await settleStream();
 stream.tick({frameMs:40,cpuMs:30});assert.deepEqual(removed,[]);assert.equal(stream.stats().active,1);
 stream.tick(cool);assert.deepEqual(removed,['far']);assert.equal(stream.stats().active,1);stream.close();
});
test('budgeted stream honors supplied upload reservation estimate',async()=>{
 let loads=0;const stream=createVisualStream({frameBudget:createOptimizationFrameBudget({maxUploadBytes:100}),estimateWork:(kind,d)=>({uploadBytes:d.bytes}),load:()=>{loads++;return {}},instantiate:()=>({}),remove:()=>{},dispose:()=>{}});
 stream.update(new Map([['a',{...placement('a'),bytes:101}],['b',{...placement('b'),bytes:50}]]));
 stream.tick({frameMs:16,cpuMs:2});await settleStream();assert.equal(loads,1);stream.close();
});

import {createOptimizationRequestQueue as createAgingQueue} from '../src/optimization-request-queue.mjs';
test('waiting priority survives refresh and remains bounded',()=>{
 let now=0;const q=createAgingQueue({now:()=>now,agingPerSecond:2,maxAgeBoost:10});
 q.enqueueAll([{key:'old',priority:0}]);now=4000;
 q.enqueueAll([{key:'old',priority:0},{key:'new',priority:7}]);
 const first=q.take(1,1)[0];assert.equal(first.key,'old');q.complete(first.key,first.token);
 q.enqueueAll([{key:'waiting',priority:0}]);now=20000;q.enqueueAll([{key:'urgent',priority:11}]);
 const next=q.take(1,1)[0];assert.equal(next.key,'new');q.complete(next.key,next.token);
 assert.equal(q.take(1,1)[0].key,'urgent');
});
test('request aging defaults off and cannot bypass dispatch limits',()=>{
 let now=0;const q=createAgingQueue({now:()=>now});q.enqueueAll([{key:'old',priority:0}]);now=100000;q.enqueueAll([{key:'new',priority:1}]);
 assert.deepEqual(q.take(0,2),[]);assert.equal(q.take(1,1)[0].key,'new');assert.deepEqual(q.take(1,1),[]);
});

import {optimizationLODTransition} from '../src/optimization-lod.mjs';
const lodTransition=(elapsedMs,options={})=>optimizationLODTransition({fromId:'far',toId:'near',ready:true,elapsedMs,...options});
test('LOD retains previous representation while target is pending',()=>{
 assert.deepEqual(lodTransition(10000,{ready:false}),{fromWeight:1,toWeight:0,complete:false});
});
test('LOD transition is smooth, bounded, monotonic and complementary',()=>{
 let previous=0;for(let ms=-10;ms<=300;ms+=5){const w=lodTransition(ms);assert.ok(w.toWeight>=previous&&w.toWeight<=1);assert.ok(Math.abs(w.fromWeight+w.toWeight-1)<1e-12);assert.equal(w.complete,ms>=250);previous=w.toWeight;}
 assert.equal(lodTransition(62.5).toWeight,.15625);assert.equal(lodTransition(125).toWeight,.5);assert.equal(lodTransition(187.5).toWeight,.84375);
});
test('LOD supports custom duration, immediate and same-tier transitions',()=>{
 assert.equal(lodTransition(50,{durationMs:100}).toWeight,.5);
 assert.deepEqual(lodTransition(0,{durationMs:0}),{fromWeight:0,toWeight:1,complete:true});
 assert.deepEqual(lodTransition(0,{toId:'far',ready:false}),{fromWeight:0,toWeight:1,complete:true});
 assert.throws(()=>lodTransition(NaN),RangeError);assert.throws(()=>lodTransition(0,{durationMs:-1}),RangeError);
});

import {createOptimizationLODAdmission} from '../src/optimization-lod.mjs';
test('shared LOD admission limits categories and releases slots',()=>{
 const admission=createOptimizationLODAdmission({maxActive:2});const budget=createOptimizationFrameBudget().beginFrame({frameMs:16,cpuMs:2});
 assert.ok(admission.tryStart('terrain:a',budget));assert.ok(admission.tryStart('building:b',budget));assert.ok(admission.tryStart('terrain:a',budget));assert.equal(admission.tryStart('tree:c',budget),false);admission.finish('terrain:a');assert.ok(admission.tryStart('tree:c',budget));admission.clear();assert.equal(admission.stats().active,0);
 const hot=createOptimizationFrameBudget().beginFrame({frameMs:40,cpuMs:30});assert.equal(admission.tryStart('road:d',hot),false);
});
test('resident reservations are independent of upload and rejected atomically',()=>{
 const scheduler=createOptimizationFrameBudget({maxResidentBytes:100,maxUploadBytes:80});const frame=scheduler.beginFrame({frameMs:16,cpuMs:2,residentBytes:60});
 assert.ok(frame.reserve({residentIncreaseBytes:30,uploadBytes:20}));const before=frame.stats();assert.equal(frame.reserve({residentIncreaseBytes:11,uploadBytes:1}),false);assert.deepEqual(frame.stats(),before);assert.ok(frame.reserve({residentIncreaseBytes:10,uploadBytes:60}));assert.equal(frame.stats().remainingResidentBytes,0);
 assert.ok(scheduler.beginFrame({frameMs:16,cpuMs:2,residentBytes:0}).reserve({residentIncreaseBytes:100}));
});
test('resident budget blocks second pending visual template across frames',async()=>{
 let finish;const started=[];const stream=createVisualStream({frameBudget:true,maxBytes:100,load:d=>{started.push(d.url);return new Promise(resolve=>{finish=resolve})},instantiate:()=>({}),remove:()=>{},dispose:()=>{}});
 const a={...placement('a'),url:'a',bytes:60},b={...placement('b'),url:'b',bytes:60};const cool={frameMs:16,cpuMs:2};stream.update(new Map([['a',a],['b',b]]));stream.tick(cool);await settleStream();stream.tick(cool);await settleStream();assert.deepEqual(started,['a']);finish({});await settleStream();stream.update(new Map([['b',b]]));stream.tick(cool);await settleStream();assert.deepEqual(started,['a','b']);stream.close();finish({});await settleStream();assert.equal(stream.stats().unknownSizes,0);
});

import {createOptimizationLODState} from '../src/optimization-lod.mjs';
const stateProfile={lod:[{id:'near',enterM:0,exitM:0},{id:'middle',enterM:20,exitM:30},{id:'far',enterM:60,exitM:80}]};
test('LOD state retains displayed tier and rejects out-of-order completions',()=>{
 const s=createOptimizationLODState(stateProfile,'far');
 const middle=s.update(45);assert.equal(middle.desired,'middle');assert.equal(middle.displayed,'far');
 const near=s.update(10);assert.equal(near.desired,'near');
 assert.equal(s.commit('middle',middle.revision),false);
 assert.equal(s.commit('near',near.revision),true);
 assert.equal(s.stats().displayed,'near');assert.equal(s.stats().pending,false);
});
test('LOD state preserves hysteresis and invalidates superseded same-tier requests',()=>{
 const s=createOptimizationLODState(stateProfile,'near');
 assert.equal(s.update(35,0).desired,'near');
 assert.equal(s.update(35,299).desired,'near');
 const first=s.update(35,300);assert.equal(first.desired,'middle');
 assert.equal(s.update(25,301).revision,first.revision);
 assert.equal(s.update(10,302).desired,'near');
 assert.equal(s.update(35,303).desired,'near');
 const again=s.update(35,603);assert.equal(again.desired,'middle');
 assert.equal(s.commit('middle',first.revision),false);
 assert.equal(s.commit('middle',again.revision),true);
 assert.equal(s.update(25,604).desired,'middle');
});
