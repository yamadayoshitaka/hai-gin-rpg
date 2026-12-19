// Resolve audio settings from shared definitions without mutating the registry.
export function resolveAudioProfile(registry,{category,classId,masterId,instanceId}={}){
 const layers=[registry?.categoriesDefaults?.[category],registry?.classes?.[classId],registry?.masters?.[masterId],registry?.instances?.[instanceId]];
 const result={events:{},voice:{},settings:{},timeline:[]};
 const timeline=new Map();
 for(const layer of layers){
  if(!layer)continue;
  for(const key of ['events','voice','settings'])for(const [name,value] of Object.entries(layer[key]??{}))if(value!==undefined)result[key][name]=value;
  if(layer.timeline===null)timeline.clear();
  else for(const event of layer.timeline??[]){
   if(!event.eventId)throw new Error('Audio timeline eventId required');
   if(event.disabled)timeline.delete(event.eventId);
   else timeline.set(event.eventId,{...timeline.get(event.eventId),...event});
  }
 }
 result.timeline=[...timeline.values()].sort((a,b)=>(a.time??0)-(b.time??0));
 return result;
}
