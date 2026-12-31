// Runtime adapter: effects are played only for explicitly registered game action events.
import {resolveActionEffect} from './action-effect-runtime.mjs';
export function createActionAudioPlayer({registry,bindings,assets,createAudio,baseUrl,effectVolume=0.65,maxConcurrent=8}){
 if(typeof createAudio!=='function')throw Error('audio factory required');
 if(!Number.isFinite(effectVolume)||effectVolume<0||effectVolume>1)throw Error('invalid effect volume');
 if(!Number.isInteger(maxConcurrent)||maxConcurrent<1||maxConcurrent>32)throw Error('invalid concurrent voice limit');
 const active=new Set();
 let disposed=false,stopGeneration=0;
 async function emit({objectId,actionId,event}){
  if(disposed)return null;
  const effect=resolveActionEffect({objectId,actionId,event,registry,bindings,assets});
  if(!effect)return null;
  if(active.size>=maxConcurrent)return null;
  const source=new URL(effect.src,baseUrl);
  if(source.origin!==new URL(baseUrl).origin)throw Error('cross-origin effect path');
  const generation=stopGeneration;
  const player=createAudio(source.href);
  player.volume=effectVolume;
  active.add(player);
  const release=()=>{active.delete(player);player.src='';};
  const onError=()=>{player.pause?.();release();};
  player.addEventListener?.('ended',release,{once:true});
  player.addEventListener?.('error',onError,{once:true});
  try{await player.play()}catch(error){onError();throw error}
  if(disposed||generation!==stopGeneration){player.pause?.();release();return null}
  return {audioId:effect.audioId,player};
 }
 function stopAll(){stopGeneration++;for(const player of active){player.pause?.();player.src='';}active.clear()}
 function dispose(){disposed=true;stopAll()}
 return {emit,stopAll,dispose};
}
