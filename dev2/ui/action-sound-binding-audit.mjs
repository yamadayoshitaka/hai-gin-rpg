// Read-only integrity gate: a mapped effect must exist in all three registered masters.
import {resolveActionEffect} from './action-effect-runtime.mjs';

export function auditActionSoundBindings({bindings,registry,actionMaster,assets}){
 if(!bindings||!Array.isArray(bindings.actionBindings))throw Error('invalid action bindings');
 if(!Array.isArray(registry?.items)||!Array.isArray(actionMaster?.actions)||!assets||typeof assets!=='object')throw Error('missing registered master');
 const ids=new Set(actionMaster.actions.map(a=>a.id));
 const duplicates=new Set(),seen=new Set();
 let events=0;
 for(const entry of bindings.actionBindings){
  if(typeof entry?.objectId!=='string'||typeof entry?.actionId!=='string'||!ids.has(entry.actionId))throw Error('unregistered action binding');
  const key=JSON.stringify([entry.objectId,entry.actionId]);
  if(seen.has(key)){duplicates.add(key);continue}
  seen.add(key);
  if(!entry.soundEvents||Array.isArray(entry.soundEvents)||typeof entry.soundEvents!=='object'||Object.keys(entry.soundEvents).length===0)throw Error('empty effect event mapping');
  for(const event of Object.keys(entry.soundEvents)){
   if(!/^[A-Za-z0-9_.:-]+$/.test(event))throw Error('invalid action event');
   resolveActionEffect({objectId:entry.objectId,actionId:entry.actionId,event,registry,bindings,assets});
   events++;
  }
 }
 if(duplicates.size)throw Error('duplicate action sound bindings');
 return {registeredBindings:seen.size,registeredEvents:events};
}
