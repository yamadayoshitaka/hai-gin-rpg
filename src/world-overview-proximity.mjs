// Pure proximity controller: emits requests, never starts facility simulation.
export function createWorldOverviewProximity(registry,worldAreaId,{preloadRadius=100,entryRadius=15,onPreload,onCancel,onEnter}={}){
 if(registry.get(worldAreaId)?.type!=='world'||!Number.isFinite(preloadRadius)||!Number.isFinite(entryRadius)||entryRadius<=0||preloadRadius<entryRadius)throw Error('Invalid proximity settings');
 let requested=new Map(),nearest=null;
 function update(position){
  const nearby=registry.nearby(worldAreaId,position,preloadRadius).filter(x=>['settlement','castle','tower','dungeon'].includes(x.area.type));
  const next=new Map(nearby.map(x=>[x.area.areaId,x.area]));
  for(const [id,area] of requested)if(!next.has(id))onCancel?.(area);
  for(const {area,distance} of nearby)if(!requested.has(area.areaId))onPreload?.(area,distance);
  requested=next;nearest=nearby.find(x=>x.distance<=entryRadius)??null;
  return {nearby,entry:nearest};
 }
 return Object.freeze({update,enter(areaId){if(!nearest||nearest.area.areaId!==areaId)return false;onEnter?.(nearest.area);return true;},clear(){for(const area of requested.values())onCancel?.(area);requested.clear();nearest=null;}});
}
