// Browser audio playback foundation; shared by character, object and area emitters.
export function createAudioEngine(registry,{maxVoices=16,spatial=null,createAudio=url=>new Audio(url)}={}){
 const assets=new Map((registry.assets??[]).map(a=>[a.audioId,a]));
 const voices=new Set(),pool=new Map();let bgm=null;
 const gain=v=>Math.max(0,Math.min(1,v.volume*(v.asset.volume??registry.defaults?.volume??1)*(v.channel==='bgm'?1:Math.max(0,1-v.distance/v.maxDistance))));
 const stopVoice=v=>{if(!voices.delete(v))return;v.audio.pause();v.audio.removeEventListener('ended',v.ended);try{v.audio.currentTime=0;}catch{} if(pool.size<32&&!pool.has(v.poolKey))pool.set(v.poolKey,v.audio);if(bgm===v)bgm=null;};
 async function play(id,{channel='se',volume=1,distance=0,maxDistance=30,loop=channel==='bgm',priority=0,emitterId=null,position=null}={}){
  const asset=assets.get(id);
  if(!asset||asset.commercialUseVerified!==true||!asset.url)return false;
  if(channel!=='bgm'&&distance>=maxDistance)return false;
  if(channel==='bgm'&&bgm?.id===id)return true;
  if(channel==='bgm'&&bgm)stopVoice(bgm);
  if(channel!=='bgm'&&[...voices].filter(v=>v.channel!=='bgm').length>=maxVoices){const victim=[...voices].filter(v=>v.channel!=='bgm').sort((a,b)=>a.priority-b.priority)[0];if(!victim||victim.priority>=priority)return false;stopVoice(victim);}
  const spatialized=Boolean(spatial&&position&&channel!=='bgm');
  const poolKey=JSON.stringify([id,spatialized]);
  const audio=pool.get(poolKey)??createAudio(asset.url);pool.delete(poolKey);
  if(spatialized)spatial.updateEmitter(audio,position);
  audio.loop=loop;audio.preload='none';
  audio.volume=Math.max(0,Math.min(1,volume*(asset.volume??registry.defaults?.volume??1)*(channel==='bgm'?1:Math.max(0,1-distance/maxDistance))));
  const v={id,audio,channel,poolKey,spatialized,asset,volume,distance,maxDistance,priority,emitterId};voices.add(v);if(channel==='bgm')bgm=v;
  v.ended=()=>stopVoice(v);audio.addEventListener('ended',v.ended,{once:true});
  try{await audio.play();return voices.has(v);}catch{stopVoice(v);return false;}
 }
 async function fadeBgm(to,duration=400){const v=bgm;if(!v)return;const from=v.audio.volume,target=Math.max(0,Math.min(1,to));const start=performance.now();await new Promise(resolve=>{function tick(){if(bgm!==v){resolve();return;}const t=Math.min(1,(performance.now()-start)/Math.max(1,duration));v.audio.volume=from+(target-from)*t;if(t>=1)resolve();else setTimeout(tick,25);}tick();});}
 return {play,fadeBgm,getBgmTargetVolume:(id,volume=1)=>Math.max(0,Math.min(1,volume*(assets.get(id)?.volume??registry.defaults?.volume??1))),updateListener:(p,f,u)=>spatial?.updateListener(p,f,u),resumeSpatial:()=>spatial?.resume(),updateEmitterPosition:(id,p)=>{for(const v of voices)if(v.emitterId===id&&v.spatialized)spatial.updateEmitter(v.audio,p);},updateEmitterDistance:(emitterId,distance)=>{for(const v of voices)if(v.emitterId===emitterId&&v.channel!=='bgm'){v.distance=Math.max(0,distance);v.audio.volume=gain(v);}},clearCache:()=>pool.clear(),stopBgm:()=>{if(bgm)stopVoice(bgm);},stopAll:()=>{for(const v of [...voices])stopVoice(v);},get activeCount(){return voices.size;}};
}
