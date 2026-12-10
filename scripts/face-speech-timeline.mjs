// Shared exact-clock playback for prerecorded audio and exported morphs.
// Call attachSpeechTimeline(audio, timeline, meshList) after loading GLB.
export function attachSpeechTimeline(audio,timeline,meshes){
 const frames=timeline.frames, keys=['A','I','U','E','O','M'];
 if(!frames?.length||!Number.isFinite(timeline.fps)||timeline.fps<=0)throw Error('invalid timeline');
 let id=0,disposed=false;
 function apply(w){
  for(const m of meshes)for(const [name,i] of Object.entries(m.morphTargetDictionary||{})){
   const n=name.toUpperCase().replace(/^VISEME[_-]?/,'');
   if(keys.includes(n))m.morphTargetInfluences[i]=Math.max(0,Math.min(1,Number(w[n])||0));
  }
 }
 function tick(){
  if(disposed)return;
  const t=Math.max(0,audio.currentTime||0),i=Math.min(frames.length-1,Math.floor(t*timeline.fps)),j=Math.min(frames.length-1,i+1);
  const a=frames[i],b=frames[j],f=Math.max(0,Math.min(1,(t-a.t)/Math.max(.0001,b.t-a.t)));
  const w={};for(const k of keys)w[k]=(a.weights[k]||0)*(1-f)+(b.weights[k]||0)*f;
  apply(audio.ended?{M:1}:w);
  if(!audio.paused&&!audio.ended)id=requestAnimationFrame(tick);
 }
 const start=()=>{cancelAnimationFrame(id);tick();};
 const stop=()=>{cancelAnimationFrame(id);apply({M:1});};
 audio.addEventListener('play',start);audio.addEventListener('seeked',start);audio.addEventListener('pause',stop);audio.addEventListener('ended',stop);
 return ()=>{disposed=true;cancelAnimationFrame(id);audio.removeEventListener('play',start);audio.removeEventListener('seeked',start);audio.removeEventListener('pause',stop);audio.removeEventListener('ended',stop);apply({M:1});};
}
