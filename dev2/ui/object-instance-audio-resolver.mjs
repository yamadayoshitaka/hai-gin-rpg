// DEV2 object-instance audio contract. Stage is an object instance with higher BGM priority
// than the containing continent; sound effects are action/event bindings, never BGM fallbacks.
export function createInstanceAudioResolver({tracks,instances,actions=[]}) {
 if(!Array.isArray(tracks)||!Array.isArray(instances)||!Array.isArray(actions))throw Error('invalid audio registry');
 const trackMap=new Map(),instanceMap=new Map(),actionMap=new Map();
 for(const t of tracks){if(!t?.id||!t.src||trackMap.has(t.id))throw Error('invalid track');trackMap.set(t.id,t)}
 for(const o of instances){if(!o?.instanceId||instanceMap.has(o.instanceId))throw Error('invalid instance');instanceMap.set(o.instanceId,o)}
 for(const a of actions){if(!a?.actionId||actionMap.has(a.actionId))throw Error('invalid action');actionMap.set(a.actionId,a)}
 for(const o of instances){
  if(o.parentInstanceId&&!instanceMap.has(o.parentInstanceId))throw Error('missing parent '+o.parentInstanceId);
  if(o.bgmId&&!trackMap.has(o.bgmId))throw Error('unregistered BGM '+o.bgmId);
 }
 // Validate every instance, including objects not currently selected by a sector.
 // Otherwise a dormant cycle could survive until runtime playback.
 for(const o of instances){
  const seen=new Set();let current=o;
  while(current){
   if(seen.has(current.instanceId))throw Error('instance parent cycle');
   seen.add(current.instanceId);
   current=current.parentInstanceId?instanceMap.get(current.parentInstanceId):null;
  }
 }
 for(const a of actions){
  if(a.soundEvents!==undefined&&(a.soundEvents===null||typeof a.soundEvents!=='object'||Array.isArray(a.soundEvents)))throw Error('invalid action sound events');
  for(const [event,id] of Object.entries(a.soundEvents||{})){
   if(!event||typeof id!=='string'||!id||!trackMap.has(id))throw Error('unregistered action audio '+id);
  }
 }
 function chain(instanceId){const found=[],seen=new Set();let id=instanceId;
  while(id){if(seen.has(id))throw Error('instance parent cycle');seen.add(id);const o=instanceMap.get(id);if(!o)throw Error('unknown instance '+id);found.push(o);id=o.parentInstanceId}
  return found;
 }
 return {
  // A stage instance wins over the continent, even when a nested object's own BGM exists.
  bgm(instanceId){const ancestry=chain(instanceId);const stage=ancestry.find(o=>o.kind==='stage'&&o.bgmId);
   const chosen=stage||ancestry.find(o=>o.bgmId);return chosen?{instanceId:chosen.instanceId,audio:trackMap.get(chosen.bgmId)}:null},
  // Object-local action effects do not replace the current stage/continent BGM.
  effect(instanceId,actionId,event){chain(instanceId);const action=actionMap.get(actionId);
   if(!action||!action.soundEvents?.[event])return null;
   return {instanceId,actionId,event,audio:trackMap.get(action.soundEvents[event])};}
 };
}
