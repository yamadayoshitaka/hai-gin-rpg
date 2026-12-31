// Runtime adapter: effects are played only for explicitly registered game action events.
import {resolveActionEffect} from './action-effect-runtime.mjs';
export function createActionAudioPlayer({registry,bindings,assets,createAudio,baseUrl,effectVolume=0.65}){
 if(typeof createAudio!=='function')throw Error('audio factory required');
 if(!Number.isFinite(effectVolume)||effectVolume<0||effectVolume>1)throw Error('invalid effect volume');
 const active=new Set();
 async function emit({objectId,actionId,event}){
  const effect=resolveActionEffect({objectId,actionId,event,registry,bindings,assets});
  if(!effect)return null;
  const source=new URL(effect.src,baseUrl);
  if(source.origin!==new URL(baseUrl).origin)throw Error('cross-origin effect path');
  const player=createAudio(source.href);
  player.volume=effectVolume;
  active.add(player);
  const release=()=>active.delete(player);
  player.addEventListener?.('ended',release,{once:true});
  player.addEventListener?.('error',release,{once:true});
  try{await player.play()}catch(error){release();throw error}
  return {audioId:effect.audioId,player};
 }
 function dispose(){for(const player of active){player.pause?.();player.src='';}active.clear()}
 return {emit,dispose};
}
