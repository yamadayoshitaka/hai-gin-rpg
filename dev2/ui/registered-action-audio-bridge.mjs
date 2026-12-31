// Dispatch only real registered 3D action events; never synthesize sound events.
import {createActionAudioPlayer} from './action-audio-player.mjs';
export function attachRegisteredActionAudio({target,registry,bindings,assets,createAudio,baseUrl,eventName='dev2:action-event',onError=()=>{},shouldPlay=()=>true}){
 if(!target?.addEventListener||!target?.removeEventListener)throw Error('event target required');
 if(typeof shouldPlay!=='function')throw Error('playback predicate required');
 const player=createActionAudioPlayer({registry,bindings,assets,createAudio,baseUrl});
 let closed=false;
 const onAction=event=>{
  if(closed||!shouldPlay()||!event?.detail)return;
  const {objectId,actionId,event:actionEvent}=event.detail;
  if(typeof objectId!=='string'||typeof actionId!=='string'||typeof actionEvent!=='string')return;
  void player.emit({objectId,actionId,event:actionEvent}).catch(onError);
 };
 target.addEventListener(eventName,onAction);
 return {stopAll(){if(!closed)player.stopAll()},dispose(){if(closed)return;closed=true;target.removeEventListener(eventName,onAction);player.dispose()}};
}
