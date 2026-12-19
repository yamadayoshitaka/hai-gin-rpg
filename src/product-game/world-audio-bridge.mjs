// Game loop bridge. The world supplies stable master IDs and world-space coordinates.
export function createWorldAudioBridge({audio,intervalMs=200,now=()=>performance.now(),onError=()=>{}}){
 let last=-Infinity,busy=false,pending=null,closed=false;
 function snapshot(world){
  const location={area:world.area?.bgmId,building:world.building?.bgmId,room:world.room?.bgmId,battle:world.combat?.active?'bgm_battle':undefined,boss:world.combat?.active&&world.combat?.boss?'bgm_boss':undefined};
  const sources=[];
  for(const [scope,items] of [['weather',world.weatherAudio??[]],['area',world.areaAudio??[]],['object',world.nearbyAudioObjects??[]]]){
   for(const item of items){
    if(!item.instanceId||!item.event||item.enabled===false)continue;
    sources.push({...item,scope});
   }
  }
  return {location,listener:world.player?.position,listenerRight:world.camera?.right,sources};
 }
 async function flush(){
  if(busy||closed)return;
  busy=true;
  try{while(pending&&!closed){const next=pending;pending=null;const results=await audio.updateWorld(next);if(Array.isArray(results))for(const r of results)if(r.status==='rejected')onError(r.reason);}}
  catch(e){onError(e);}finally{busy=false;}
 }
 function tick(world,{force=false}={}){
  if(closed)return false;
  const time=now();
  if(!force&&time-last<intervalMs)return false;
  last=time;pending=snapshot(world);void flush();return true;
 }
 function dispatch(event){
  if(closed)return Promise.resolve(false);
  const c=event.context??{};
  return Promise.resolve().then(()=>{
   switch(event.type){
    case 'footstep':return audio.footstep(c,event.surface);
    case 'impact':return audio.impact(c,event.material,event.strength);
    case 'dialogue':return audio.dialogue(event.characterId,event.dialogueId,{instanceId:c.instanceId});
    case 'effect':return audio.event(c,event.event);
    default:return false;
   }
  }).catch(e=>{onError(e);return false;});
 }
 function dispose(){closed=true;pending=null;audio.stopAll();}
 return {tick,dispatch,dispose};
}
