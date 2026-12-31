import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {auditActionSoundBindings} from '../dev2/ui/action-sound-binding-audit.mjs';
const json=path=>JSON.parse(readFileSync(new URL('../dev2/'+path,import.meta.url),'utf8'));
const registry=json('objects/registry.json');
const actionMaster=json('objects/action-master.json');
const assets=json('audio/assets/audio-assets.json');
const current=json('objects/instance-audio-bindings.json');

test('live DEV2 action-effect catalog audits without inventing missing sound bindings',()=>{
 const result=auditActionSoundBindings({bindings:current,registry,actionMaster,assets});
 assert.equal(result.registeredBindings,current.actionBindings.length);
 assert.equal(result.registeredEvents,current.actionBindings.reduce((count,item)=>count+Object.keys(item.soundEvents||{}).length,0));
});
test('sound audit rejects unknown actions, objects, and duplicate mappings',()=>{
 const fixture={items:[{id:'registered',active:true}]};
 const master={actions:[{id:'strike'}]};
 const catalog={hit:{category:'effect',url:'assets/hit.ogg',licenseVerified:true,commercialUse:true,redistributionAllowed:true}};
 const good={actionBindings:[{objectId:'registered',actionId:'strike',soundEvents:{impact:'hit'}}]};
 const args={bindings:good,registry:fixture,actionMaster:master,assets:catalog};
 assert.deepEqual(auditActionSoundBindings(args),{registeredBindings:1,registeredEvents:1});
 assert.throws(()=>auditActionSoundBindings({...args,bindings:{actionBindings:[{...good.actionBindings[0],actionId:'unknown'}]}}),/unregistered action/);
 assert.throws(()=>auditActionSoundBindings({...args,bindings:{actionBindings:[{...good.actionBindings[0],objectId:'unknown'}]}}),/unregistered/);
 assert.throws(()=>auditActionSoundBindings({...args,bindings:{actionBindings:[...good.actionBindings,...good.actionBindings]}}),/duplicate/);
 assert.throws(()=>auditActionSoundBindings({...args,assets:{}}),/unapproved/);
});
