import {resolveAudioProfile} from './audio-profile-resolver.mjs';
export function createAudioPlaybackEngine({registry,assets,createAudio=url=>new Audio(url),speak,random=Math.random}){
 let bgm=null,bgmId=null; const effects=new Set(); const previous=new Map();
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
 async function setBgm(context){
  const p=profile(context),entry=p.events.bgm;
  const id=entry&&!entry.disabled?(typeof entry==='string'?entry:entry.assetId):null;
  if(id===bgmId&&bgm&&!bgm.paused)return true;
  if(bgm)bgm.pause();bgm=null;bgmId=null;
  if(!id||!source(id))return false;
  const audio=createAudio(source(id));audio.loop=true;audio.volume=Math.max(0,Math.min(1,entry.volume??p.settings.bgmVolume??1));
  bgm=audio;bgmId=id;
  try{await audio.play();return bgm===audio;}catch(e){if(bgm===audio){bgm=null;bgmId=null;}throw e;}
 }
 async function playDialogue(context,line){
  if(!speak)throw new Error('Speech adapter not configured');
  return speak({text:line.text,reading:line.reading??line.text,voice:{...profile(context).voice,...line.voice}});
 }
 function stopAll(){if(bgm)bgm.pause();bgm=null;bgmId=null;for(const audio of effects)audio.pause();effects.clear();previous.clear();}
 return {playEvent,setBgm,playDialogue,stopAll};
}
