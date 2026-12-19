// Logical transitions only. Host prepares assets and switches rendering after commit.
export function createWorldAreaSession(registry,initialAreaId,initialPosition){
 const position=(p,n)=>{if(!Array.isArray(p)||p.length!==n||!p.every(Number.isFinite))throw TypeError('Invalid position');return Object.freeze([...p]);};
 const initial=registry.get(initialAreaId);if(initial?.type!=='world')throw Error('Initial world required');
 let active=initial,location=position(initialPosition,2),returnPoint=null,pending=null,generation=0;
 function begin(targetId){
  const target=registry.get(targetId);if(!target||target.areaId===active.areaId)throw Error('Invalid destination');
  if(active.type==='world'&&target.worldAreaId!==active.areaId)throw Error('Destination outside current world');
  if(active.type!=='world'&&(target.type!=='world'||target.areaId!==active.worldAreaId))throw Error('Return to parent world first');
  pending=Object.freeze({token:++generation,from:active.areaId,to:target.areaId,spawn:target.type==='world'?returnPoint.position:target.entrySpawn});
  return pending;
 }
 return Object.freeze({
  begin,
  commit(token){if(pending?.token!==token)return false;const target=registry.get(pending.to);if(active.type==='world')returnPoint=Object.freeze({areaId:active.areaId,position:location});location=pending.spawn;active=target;if(active.type==='world')returnPoint=null;pending=null;return true;},
  cancel(token){if(pending?.token!==token)return false;pending=null;return true;},
  updatePosition(p){if(pending)throw Error('Transition pending');location=position(p,active.type==='world'?2:3);},
  snapshot(){return Object.freeze({areaId:active.areaId,type:active.type,position:location,returnPoint,pending});}
 });
}
