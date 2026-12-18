import test from 'node:test';
import assert from 'node:assert/strict';
import {createOptimizationRequestQueue} from '../src/optimization-request-queue.mjs';
const req=(key,priority=1)=>({key,priority});
test('bulk registration and deduplication',()=>{const q=createOptimizationRequestQueue();q.enqueueAll([req('a'),req('b'),req('a',3)]);assert.deepEqual(q.stats(),{pending:2,running:0});assert.equal(q.take(1,2)[0].key,'a');});
test('stable priority and concurrency limits',()=>{const q=createOptimizationRequestQueue();q.enqueueAll([req('a'),req('b',2),req('c',2)]);const r=q.take(3,2);assert.deepEqual(r.map(x=>x.key),['b','c']);assert.deepEqual(q.take(1,2),[]);assert.ok(q.complete(r[0].key,r[0].token));assert.equal(q.take(1,2)[0].key,'a');});
test('cancel pending and reject stale completion',()=>{const q=createOptimizationRequestQueue();q.enqueueAll([req('a'),req('b')]);const [r]=q.take(1,1);q.retainOnly([]);assert.equal(q.stats().pending,0);assert.equal(q.complete(r.key,r.token+1),false);assert.equal(q.complete(r.key,r.token),false);assert.equal(q.stats().running,0);});
test('invalid batch is atomic',()=>{const q=createOptimizationRequestQueue();assert.throws(()=>q.enqueueAll([req('a'),req('',1)]));assert.equal(q.stats().pending,0);assert.throws(()=>q.take(-1,1));});
test('running request is not duplicated',()=>{const q=createOptimizationRequestQueue();q.enqueueAll([req('a')]);q.take(1,1);q.enqueueAll([req('a',9)]);assert.equal(q.stats().pending,0);});
