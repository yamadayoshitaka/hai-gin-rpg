import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveActionEffect,assignActionEffect} from '../dev2/ui/action-effect-runtime.mjs';
const registry={items:[{id:'rock',active:true},{id:'retired',active:false}]};
const assets={hit:{category:'effect',url:'assets/hit.ogg',licenseVerified:true,commercialUse:true,redistributionAllowed:true},bad:{category:'effect',url:'assets/bad.ogg',licenseVerified:false,commercialUse:true,redistributionAllowed:true}};
const bindings={continent:{instanceId:'continent',bgmId:'field'},stages:[],objectInstances:[],actionBindings:[]};
test('approved action effect binds to registered object and keeps BGM untouched',()=>{
 const next=assignActionEffect({bindings,objectId:'rock',actionId:'break',event:'impact',audioId:'hit',registry,assets,registeredActionIds:['break']});
 assert.equal(resolveActionEffect({objectId:'rock',actionId:'break',event:'impact',registry,bindings:next,assets}).src,'../audio/assets/hit.ogg');
 assert.equal(next.continent.bgmId,'field');assert.equal(bindings.actionBindings.length,0);
 assert.equal(resolveActionEffect({objectId:'rock',actionId:'break',event:'missing',registry,bindings:next,assets}),null);
});
test('rejects unknown object, unknown action and unapproved sound',()=>{
 const base={bindings,objectId:'rock',actionId:'break',event:'impact',audioId:'hit',registry,assets,registeredActionIds:['break']};
 assert.throws(()=>assignActionEffect({...base,objectId:'missing'}),/unregistered/);
 assert.throws(()=>assignActionEffect({...base,objectId:'retired'}),/inactive/);
 assert.throws(()=>assignActionEffect({...base,actionId:'unknown'}),/unregistered action/);
 assert.throws(()=>assignActionEffect({...base,audioId:'bad'}),/unapproved/);
});

test('action effect assignment refuses malformed master and invalid target',()=>{
 const args={bindings,objectId:'rock',actionId:'break',event:'impact',audioId:'hit',registry,assets,registeredActionIds:['break']};
 assert.throws(()=>assignActionEffect({...args,bindings:{}}),/invalid action bindings/);
 assert.throws(()=>assignActionEffect({...args,bindings:null}),/invalid action bindings/);
 assert.throws(()=>assignActionEffect({...args,objectId:''}),/invalid action target|unregistered/);
 assert.equal(bindings.actionBindings.length,0);
});
