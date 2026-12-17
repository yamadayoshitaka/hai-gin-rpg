// Independent weather, area and object loops. Call update from the game audio tick.
export function createAmbienceEngine({assets,createAudio=url=>new Audio(url),maxObjectLoops=8,maxGlobalLoops=4}){
 const active=new Map();
 let revision=0;
 const clamp=n=>Math.max(0,Math.min(1,n));
 const urlFor=id=>typeof assets[id]==='string'?assets[id]:assets[id]?.url;
 function stop(key){const state=active.get(key);if(state){active.delete(key);state.audio.pause();}}
 function distance(a,b){return Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);}
 function positionValid(p){return p&&[p.x,p.y,p.z].every(Number.isFinite);}
 async function update({listener,sources=[]}={}){
  const tick=++revision;
  const candidates=new Map();
  for(const s of sources){
   if(!s||s.enabled===false||!s.instanceId||!s.assetId||!['weather','area','object'].includes(s.scope))continue;
   const url=urlFor(s.assetId);if(!url)continue;
   const key=JSON.stringify([s.scope,s.instanceId,s.event??'ambience']);
   let gain=clamp(Number.isFinite(s.volume)?s.volume:1);
   if(s.scope==='object'){
    if(!positionValid(listener)||!positionValid(s.position))continue;
    const far=Number.isFinite(s.maxDistance)&&s.maxDistance>0?s.maxDistance:25;
    const near=Math.min(far,Math.max(0,Number.isFinite(s.minDistance)?s.minDistance:2));
    const d=distance(listener,s.position);
    if(d>=far)continue;
    gain*=d<=near?1:1-(d-near)/(far-near);
   }
   if(gain>0)candidates.set(key,{key,url,gain,scope:s.scope});
  }
  const sorted=[...candidates.values()].sort((a,b)=>b.gain-a.gain||a.key.localeCompare(b.key));
  const chosen=[...sorted.filter(x=>x.scope==='object').slice(0,Math.max(0,maxObjectLoops)),...sorted.filter(x=>x.scope!=='object').slice(0,Math.max(0,maxGlobalLoops))];
  const wanted=new Map(chosen.map(x=>[x.key,x]));
  for(const [key,state] of active)if(!wanted.has(key)||wanted.get(key).url!==state.url)stop(key);
  const pending=[];
  for(const item of chosen){
   const existing=active.get(item.key);
   if(existing){existing.audio.volume=item.gain;continue;}
   const audio=createAudio(item.url);audio.loop=true;audio.volume=item.gain;
   const state={audio,url:item.url};active.set(item.key,state);
   pending.push(Promise.resolve().then(()=>audio.play()).then(()=>{
    if(active.get(item.key)!==state)audio.pause();
   }).catch(()=>{
    if(active.get(item.key)===state)stop(item.key);
   }));
  }
  await Promise.all(pending);
  return {current:tick===revision,activeLoops:active.size};
 }
 function stopAll(){revision++;for(const key of [...active.keys()])stop(key);}
 return {update,stopAll,getActiveCount:()=>active.size};
}
