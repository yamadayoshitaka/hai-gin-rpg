export function createPhysicsAudioPlayer(registry, {baseUrl, voiceBudget=24} = {}) {
  const assets = new Map(registry.assets.map(a=>[a.id,a]));
  const voices = new Set(), loops = new Map();
  const gain = b => Math.max(0,Math.min(1,b.gain ?? 1));
  function stop(v) { v.audio.pause(); voices.delete(v); if(v.key) loops.delete(v.key); }
  function start(b,key) {
    const asset=assets.get(b.audioId);
    if(!asset?.path || asset.status!=='ready') return null;
    if(voices.size>=voiceBudget) return null;
    const audio=new Audio(new URL(asset.path,baseUrl ?? import.meta.url).href);
    audio.volume=gain(b); audio.loop=!!key;
    const v={audio,key,id:b.audioId}; voices.add(v);
    if(key) loops.set(key,v);
    audio.addEventListener('ended',()=>stop(v),{once:true});
    audio.play().catch(()=>stop(v));
    return v;
  }
  return {
    play(b){return start(b,null);},
    updateLoop(instance,event,b){
      const key=JSON.stringify([instance,event]); const v=loops.get(key);
      if(v && v.id===b.audioId){v.audio.volume=gain(b);return;}
      if(v) stop(v); start(b,key);
    },
    stopLoop(instance,event){const v=loops.get(JSON.stringify([instance,event]));if(v)stop(v);},
    dispose(){for(const v of [...voices])stop(v);}
  };
}
