import {createAudioPlaybackEngine} from './audio-playback-engine.mjs';
import {createAmbienceEngine} from './audio-ambience-engine.mjs';
import {createMaterialAudioRouter} from './material-audio-router.mjs';
import {createBgmContextRouter} from './bgm-context-router.mjs';
import {createCharacterDialogueAudio} from './character-dialogue-audio.mjs';
import {resolveAudioProfile} from './audio-profile-resolver.mjs';
export function createGameAudioAdapter({registry,assets,bgmMaster,characters={},dialogues={},createAudio,createAmbienceAudio,speak,allowPendingPreview=false}){
 const available=Object.fromEntries(Object.entries(assets).filter(([,a])=>allowPendingPreview||(a.licenseVerified===true&&a.commercialUse===true&&a.redistributionAllowed===true)));
 const playback=createAudioPlaybackEngine({registry,assets:available,createAudio,speak});
 const ambience=createAmbienceEngine({assets:available,createAudio:createAmbienceAudio??createAudio});
 const material=createMaterialAudioRouter({registry,engine:playback});
 const bgm=createBgmContextRouter({master:bgmMaster,engine:playback,assets:available});
 const dialogue=createCharacterDialogueAudio({characters,dialogues,audioEngine:playback});
 let stopped=false;
 function ambienceSources(sources){
  return sources.flatMap(s=>{
   const context={category:s.scope,classId:s.classId??s.scope+':'+s.event,masterId:s.masterId,instanceId:s.instanceId};
   const p=resolveAudioProfile(registry,context),entry=p.events[s.event];
   if(!entry||entry.disabled||entry.loop!==true||!available[entry.assetId])return [];
   return [{...s,assetId:entry.assetId,volume:s.volume??entry.volume??p.settings.volume??1}];
  });
 }
 async function updateWorld({location={},listener,listenerRight,sources=[]}={}){
  if(stopped)return false;
  const results=await Promise.allSettled([bgm.update(location),ambience.update({listener,listenerRight,sources:ambienceSources(sources)})]);
  return results;
 }
 function stopAll(){stopped=true;playback.stopAll();ambience.stopAll();bgm.invalidate();}
 return {updateWorld,footstep:(...args)=>stopped?false:material.footstep(...args),impact:(...args)=>stopped?false:material.impact(...args),event:(...args)=>stopped?false:playback.playEvent(...args),dialogue:(...args)=>stopped?false:dialogue.play(...args),stopAll};
}
