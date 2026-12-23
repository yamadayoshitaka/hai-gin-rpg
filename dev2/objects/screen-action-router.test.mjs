import test from 'node:test';
import assert from 'node:assert/strict';
import {createScreenActionRouter} from './screen-action-router.mjs';
const screenMaster={screens:[{id:'field',components:[{ref:'button'}]}],components:[{id:'button',events:{press:'walk'}}]};
const actionMaster={actions:[{id:'walk'}]};
const objectMaster={items:[{id:'hero',status:'candidate'},{id:'old',status:'retired'}]};
test('screen master is sole dispatch entry and deleted objects are rejected',async()=>{
 const calls=[];const router=createScreenActionRouter({screenMaster,actionMaster,objectMaster,dispatch:async x=>(calls.push(x),{ok:true})});
 assert.deepEqual(router.visibleObjects().map(x=>x.id),['hero']);
 assert.equal((await router.invoke({screenId:'field',componentId:'button',eventId:'press',objectId:'old'})).reason,'deletedOrUnknownObject');
 assert.equal((await router.invoke({screenId:'missing',componentId:'button',eventId:'press',objectId:'hero'})).reason,'unregisteredScreen');
 assert.equal((await router.invoke({screenId:'field',componentId:'button',eventId:'unknown',objectId:'hero'})).reason,'unregisteredAction');
 assert.equal((await router.invoke({screenId:'field',componentId:'button',eventId:'press',objectId:'hero'})).ok,true);
 assert.equal(calls.length,1);
});
