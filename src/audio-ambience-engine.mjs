// Independent weather, area and object loops. Call update from the game audio tick.
export function createAmbienceEngine({assets,createAudio=url=>new Audio(url),maxObjectLoops=8,maxGlobalLoops=4,crossfadeSeconds=2}){
 const active=new Map(),retiring=new Set();
 const fade=Math.max(0,Math.min(5,Number(crossfadeSeconds)||0));
 function dispose(state){clearTimeout(state.timer);state.audio.pause();state.audio.dispose?.();retiring.delete(state);}
 function retire(state){if(!fade||!state.audio.fadeTo){dispose(state);return;}while(retiring.size>=Math.max(1,maxObjectLoops+maxGlobalLoops))dispose(retiring.values().next().value);retiring.add(state);state.audio.fadeTo(0,fade);state.timer=setTimeout(()=>dispose(state),fade*1000);}
 let revision=0;
 const clamp=n=>Math.max(0,Math.min(1,n));
 const urlFor=id=>typeof assets[id]==='string'?assets[id]:assets[id]?.url;
 function stop(key,smooth=false){const state=active.get(key);if(state){active.delete(key);if(smooth)retire(state);else dispose(state);}}
 function distance(a,b){return Math.hypot(a.x-b.x,a.y-b.y,a.z-b.z);}
 function positionValid(p){return p&&[p.x,p.y,p.z].every(Number.isFinite);}
 async function update({listener,listenerRight={x:1,y:0,z:0},sources=[]}={}){
  const tick=++revision;
  const candidates=new Map();
  for(const s of sources){
   if(!s||s.enabled===false||!s.instanceId||!s.assetId||!['weather','area','object'].includes(s.scope))continue;
   const url=urlFor(s.assetId);if(!url)continue;
   const key=JSON.stringify([s.scope,s.instanceId,s.event??'ambience']);
   let pan=0;
   let gain=clamp(Number.isFinite(s.volume)?s.volume:1);
   if(s.scope==='object'){
    if(!positionValid(listener)||!positionValid(s.position))continue;
    const far=Number.isFinite(s.maxDistance)&&s.maxDistance>0?s.maxDistance:25;
    const near=Math.min(far,Math.max(0,Number.isFinite(s.minDistance)?s.minDistance:2));
    const d=distance(listener,s.position);
    if(d>=far)continue;
    if(d>0&&positionValid(listenerRight)){const length=Math.hypot(listenerRight.x,listenerRight.y,listenerRight.z);if(length>0)pan=Math.max(-1,Math.min(1,((s.position.x-listener.x)*listenerRight.x+(s.position.y-listener.y)*listenerRight.y+(s.position.z-listener.z)*listenerRight.z)/(d*length)));}
    gain*=d<=near?1:1-(d-near)/(far-near);
   }
   if(gain>0)candidates.set(key,{key,url,gain,pan,scope:s.scope});
  }
  const sorted=[...candidates.values()].sort((a,b)=>b.gain-a.gain||a.key.localeCompare(b.key));
  const chosen=[...sorted.filter(x=>x.scope==='object').slice(0,Math.max(0,maxObjectLoops)),...sorted.filter(x=>x.scope!=='object').slice(0,Math.max(0,maxGlobalLoops))];
  const wanted=new Map(chosen.map(x=>[x.key,x]));
  for(const [key,state] of active)if(!wanted.has(key)||wanted.get(key).url!==state.url)stop(key,true);
  const pending=[];
  for(const item of chosen){
   const existing=active.get(item.key);
   if(existing){if(existing.audio.fadeTo)existing.audio.fadeTo(item.gain,0.1);else existing.audio.volume=item.gain;existing.audio.setPan?.(item.pan);continue;}
   const audio=createAudio(item.url);audio.loop=true;audio.volume=audio.fadeTo&&fade?0:item.gain;audio.setPan?.(item.pan);if(audio.fadeTo&&fade)audio.fadeTo(item.gain,fade);
   const state={audio,url:item.url};active.set(item.key,state);
   pending.push(Promise.resolve().then(()=>audio.play()).then(()=>{
    if(active.get(item.key)!==state&&!retiring.has(state))audio.pause();
   }).catch(()=>{
    if(active.get(item.key)===state)stop(item.key);else if(retiring.has(state))dispose(state);
   }));
  }
  await Promise.all(pending);
  return {current:tick===revision,activeLoops:active.size};
 }
 function stopAll(){revision++;for(const key of [...active.keys()])stop(key);for(const state of [...retiring])dispose(state);}
 return {update,stopAll,getActiveCount:()=>active.size};
}

// Browser adapter: supply an AudioContext resumed by a user gesture.
export function createSpatialAmbienceAudioFactory(context,{createMedia=url=>new Audio(url)}={}){
 return url=>{
  const media=createMedia(url);
  const source=context.createMediaElementSource(media),gain=context.createGain(),pan=context.createStereoPanner();
  source.connect(gain);gain.connect(pan);pan.connect(context.destination);
  let disposed=false;
  function fadeTo(value,seconds=0){
   if(disposed)return;
   const now=context.currentTime,p=gain.gain;
   if(p.cancelAndHoldAtTime)p.cancelAndHoldAtTime(now);else{const current=p.value;p.cancelScheduledValues(now);p.setValueAtTime(current,now);}
   p.linearRampToValueAtTime(Math.max(0,Math.min(1,value)),now+Math.max(0,seconds));
  }
  return {get loop(){return media.loop;},set loop(v){media.loop=v;},get volume(){return gain.gain.value;},set volume(v){fadeTo(v,0);},fadeTo,setPan(v){if(!disposed)pan.pan.setTargetAtTime(Math.max(-1,Math.min(1,v)),context.currentTime,0.05);},play(){return media.play();},pause(){media.pause();},dispose(){if(disposed)return;disposed=true;media.pause();source.disconnect();gain.disconnect();pan.disconnect();media.removeAttribute?.('src');media.load?.();}};
 };
}
