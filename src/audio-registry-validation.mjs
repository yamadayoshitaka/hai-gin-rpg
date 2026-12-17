// Validate registry references and event timing; no playback side effects.
export function validateAudioRegistry(registry){
 const errors=[],ids=new Set();
 const fail=(path,message)=>errors.push({path,message});
 for(const [i,a] of (registry.assets??[]).entries()){
  if(typeof a.audioId!=='string'||!a.audioId.trim())fail('assets.'+i,'audioId required');
  else if(ids.has(a.audioId))fail('assets.'+i,'duplicate audioId');
  else ids.add(a.audioId);
 }
 const ref=(id,path)=>{if(id!==null&&(typeof id!=='string'||!ids.has(id)))fail(path,'unknown audioId');};
 for(const group of ['categoriesDefaults','classes','masters','instances']){
  for(const [key,p] of Object.entries(registry[group]??{})){
   const path=group+'.'+key;
   for(const [event,id] of Object.entries(p.events??{}))ref(id,path+'.events.'+event);
   if(p.voice?.profileId!=null&&!Object.hasOwn(registry.voiceProfiles??{},p.voice.profileId))fail(path+'.voice.profileId','unknown voice profile');
   const seen=new Set();
   for(const [i,e] of (p.timeline??[]).entries()){
    const at=path+'.timeline.'+i;
    if(typeof e.eventId!=='string'||!e.eventId||seen.has(e.eventId))fail(at,'missing or duplicate eventId');
    seen.add(e.eventId);
    if(e.disabled)continue;
    if(e.time!==undefined&&(!Number.isFinite(e.time)||e.time<0))fail(at,'invalid time');
    if(e.audioId!==undefined)ref(e.audioId,at+'.audioId');
   }
  }
 }
 return {valid:errors.length===0,errors};
}
