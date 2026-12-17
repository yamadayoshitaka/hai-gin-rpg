// Shared environment bus; connect spatial SE outputs here, not music.
export function createEnvironmentAudioBus(context,registry){
 const input=context.createGain(),filter=context.createBiquadFilter(),dry=context.createGain(),wet=context.createGain(),reverb=context.createConvolver();
 filter.type='lowpass';input.connect(filter);filter.connect(dry);filter.connect(reverb);reverb.connect(wet);dry.connect(context.destination);wet.connect(context.destination);
 const cache=new Map();
 function apply(settings={}){
  const id=settings.environmentProfileId??registry.environmentInheritance?.defaultProfileId??'plain';
  const p={...registry.environmentProfiles?.[id],...settings.environmentOverrides};
  const clamp=(v,min,max,fallback)=>Number.isFinite(v)?Math.min(max,Math.max(min,v)):fallback;
  const mix=clamp(p.reverbMix,0,1,0),decay=clamp(p.decaySeconds,0.1,5,0.3),hz=clamp(p.lowpassHz,20,context.sampleRate/2,context.sampleRate/2);
  const key=decay.toFixed(2);
  if(!cache.has(key)){
   const n=Math.ceil(context.sampleRate*decay),b=context.createBuffer(2,n,context.sampleRate);
   for(let ch=0;ch<2;ch++){const a=b.getChannelData(ch);for(let i=0;i<n;i++)a[i]=(Math.random()*2-1)*Math.pow(1-i/n,3);}
   if(cache.size>=8)cache.delete(cache.keys().next().value);
   cache.set(key,b);
  }
  if(reverb.buffer!==cache.get(key))reverb.buffer=cache.get(key);
  const t=context.currentTime;
  filter.frequency.setTargetAtTime(hz,t,0.08);dry.gain.setTargetAtTime(1-mix,t,0.08);wet.gain.setTargetAtTime(mix,t,0.08);
 }
 wet.gain.value=0;dry.gain.value=1;apply();
 return {input,apply,dispose(){input.disconnect();filter.disconnect();dry.disconnect();wet.disconnect();reverb.disconnect();cache.clear();}};
}
