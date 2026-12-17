import {resolveAudioProfile} from './audio-profile-resolver.mjs';
export function createAudioPlaybackEngine({registry,assets,createAudio=url=>new Audio(url),speak,random=Math.random,bgmFadeMs=2000,now=()=>performance.now(),schedule=fn=>setTimeout(fn,25),cancel=clearTimeout}){
 let bgm=null,bgmId=null,fadeTimer=null,revision=0; const fading=new Set(); const effects=new Set(); const previous=new Map();
 const profile=context=>resolveAudioProfile(registry,context);
 function source(id){const asset=assets[id];return typeof asset==='string'?asset:asset?.url;}
 async function playEvent(context,event){
  const p=profile(context),entry=p.events[event];
  if(entry==null||entry===false||entry.disabled)return false;
  let id=typeof entry==='string'?entry:entry.assetId;
  if(Array.isArray(entry.assetIds)){
   const valid=[...new Set(entry.assetIds)].filter(x=>source(x));
   const key=JSON.stringify([context?.category,context?.classId,context?.masterId,context?.instanceId,event]);
   const alternatives=valid.filter(x=>x!==previous.get(key));
   const pool=alternatives.length?alternatives:valid;
   if(pool.length)id=pool[Math.min(pool.length-1,Math.max(0,Math.floor(random()*pool.length)))];
   if(id&&source(id))previous.set(key,id);
  }
  const url=source(id);
  if(!url)return false;
  const audio=createAudio(url);audio.volume=Math.max(0,Math.min(1,entry.volume??p.settings.volume??1));
  effects.add(audio);const cleanup=()=>effects.delete(audio);
  audio.addEventListener('ended',cleanup,{once:true});audio.addEventListener('error',cleanup,{once:true});
  try{await audio.play();return true;}catch(e){cleanup();throw e;}
 }
 function clearFade(){if(fadeTimer!==null)cancel(fadeTimer);fadeTimer=null;for(const audio of fading)audio.pause();fading.clear();}
 async function setBgm(context){
  const p=profile(context),entry=p.events.bgm;
  const id=entry&&!entry.disabled?(typeof entry==='string'?entry:entry.assetId):null;
  if(id===bgmId&&bgm&&!bgm.paused)return true;
  const token=++revision;
  clearFade();
  const old=bgm;
  const url=id&&source(id);
  if(!url){if(old)old.pause();bgm=null;bgmId=null;return false;}
  const audio=createAudio(url);audio.loop=true;
  const target=Math.max(0,Math.min(1,entry.volume??p.settings.bgmVolume??1));
  audio.volume=old&&bgmFadeMs>0?0:target;
  try{await audio.play();}catch(e){audio.pause();throw e;}
  if(token!==revision){audio.pause();return false;}
  bgm=audio;bgmId=id;
  if(!old)return true;
  if(bgmFadeMs<=0){old.pause();return true;}
  fading.add(old);
  const start=now(),initial=old.volume;
  const tick=()=>{
   if(token!==revision)return;
   const t=Math.max(0,Math.min(1,(now()-start)/bgmFadeMs));
   old.volume=initial*(1-t);audio.volume=target*t;
   if(t>=1){old.pause();fading.delete(old);fadeTimer=null;}
   else fadeTimer=schedule(tick);
  };
  tick();return true;
 }
 async function playDialogue(context,line){
  if(!speak)throw new Error('Speech adapter not configured');
  return speak({text:line.text,reading:line.reading??line.text,voice:{...profile(context).voice,...line.voice}});
 }
 function stopAll(){revision++;clearFade();if(bgm)bgm.pause();bgm=null;bgmId=null;for(const audio of effects)audio.pause();effects.clear();previous.clear();}
 return {playEvent,setBgm,playDialogue,stopAll};
}
