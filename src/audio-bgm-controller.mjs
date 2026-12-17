// Select BGM from active area/building/room/combat contexts.
import {resolveAudioProfile} from './audio-profile-resolver.mjs';
export function selectBgm(registry,contexts=[]){
 const priorities={world:0,area:10,building:20,room:30,combat:40,boss:50};
 for(const c of [...contexts].sort((a,b)=>(b.priority??priorities[b.kind]??0)-(a.priority??priorities[a.kind]??0))){
  const p=resolveAudioProfile(registry,c.identity);
  const id=p.events.bgm;
  if(typeof id==='string'&&id)return {audioId:id,volume:p.settings.bgmVolume??1};
  if(p.settings.silenceBgm===true)return null;
 }
 return null;
}
export function createBgmController(registry,engine){
 let current=null,queue=Promise.resolve(),revision=0;
 return {update(contexts){
  const target=selectBgm(registry,contexts),request=++revision;
  queue=queue.catch(()=>{}).then(async()=>{
   if(request!==revision)return false;
   if(!target){await engine.fadeBgm(0);if(request!==revision)return false;engine.stopBgm();current=null;return true;}
   if(current===target.audioId){await engine.fadeBgm(engine.getBgmTargetVolume(target.audioId,target.volume));return true;}
   if(current){await engine.fadeBgm(0);if(request!==revision)return false;}
   const ok=await engine.play(target.audioId,{channel:'bgm',volume:0,loop:true});
   current=ok?target.audioId:null;if(ok&&request===revision)await engine.fadeBgm(engine.getBgmTargetVolume(target.audioId,target.volume));return ok;
  });return queue;
 },reset(){revision++;queue=queue.catch(()=>{}).then(()=>{engine.stopBgm();current=null;});return queue;}};
}
