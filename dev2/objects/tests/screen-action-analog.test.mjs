import test from 'node:test';
import assert from 'node:assert/strict';
import {createScreenActionRouter} from '../screen-action-router.mjs';

const screenMaster={
 components:[{id:'analog-stick',kind:'analog',axes:2,events:{move:'walk'}}],
 screens:[{id:'viewer',components:[{ref:'analog-stick'}]}]
};
const actionMaster={actions:[{id:'walk'}]};
const objectMaster={items:[]};
test('shared analog router validates finite numeric unit-circle axes',async()=>{
 const received=[];
 const router=createScreenActionRouter({screenMaster,actionMaster,objectMaster,dispatch:async value=>{received.push(value);return {ok:true}}});
 for(const payload of [{x:0,z:0},{x:0.6,z:-0.8},{x:-1,z:0}]){
  assert.equal((await router.invoke({screenId:'viewer',componentId:'analog-stick',eventId:'move',payload})).ok,true);
 }
 for(const payload of [{x:'0',z:0},{x:null,z:0},{x:NaN,z:0},{x:Infinity,z:0},{x:1,z:1},{x:0},{z:0},{}]){
  assert.deepEqual(await router.invoke({screenId:'viewer',componentId:'analog-stick',eventId:'move',payload}),{ok:false,reason:'invalidStickAxes'});
 }
 assert.equal(received.length,3);
 assert.deepEqual(await router.invoke({screenId:'missing',componentId:'analog-stick',eventId:'move',payload:{x:0,z:0}}),{ok:false,reason:'unregisteredScreen'});
});
