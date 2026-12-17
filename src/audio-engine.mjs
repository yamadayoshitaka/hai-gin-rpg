// Browser audio playback foundation; shared by character, object and area emitters.
export function createAudioEngine(registry,{maxVoices=16,createAudio=url=>new Audio(url)}={}){
 const assets=new Map((registry.assets??[]).map(a=>[a.audioId,a]));
 const voices=new Set();let bgm=null;
 const stopVoice=v=>{v.audio.pause();voices.delete(v);if(bgm===v)bgm=null;};
 async function play(id,{channel='se',volume=1,distance=0,maxDistance=30,loop=channel==='bgm'}={}){
  const asset=assets.get(id);
  if(!asset||asset.commercialUseVerified!==true||!asset.url)return false;
  if(channel!=='bgm'&&distance>=maxDistance)return false;
  if(channel==='bgm'&&bgm?.id===id)return true;
  if(channel==='bgm'&&bgm)stopVoice(bgm);
  if(channel!=='bgm'&&[...voices].filter(v=>v.channel!=='bgm').length>=maxVoices)return false;
  const audio=createAudio(asset.url);
  audio.loop=loop;audio.preload='none';
  audio.volume=Math.max(0,Math.min(1,volume*(asset.volume??registry.defaults?.volume??1)*(channel==='bgm'?1:Math.max(0,1-distance/maxDistance))));
  const v={id,audio,channel};voices.add(v);if(channel==='bgm')bgm=v;
  audio.addEventListener('ended',()=>stopVoice(v),{once:true});
  try{await audio.play();return voices.has(v);}catch{stopVoice(v);return false;}
 }
 return {play,stopBgm:()=>{if(bgm)stopVoice(bgm);},stopAll:()=>{for(const v of [...voices])stopVoice(v);},get activeCount(){return voices.size;}};
}
