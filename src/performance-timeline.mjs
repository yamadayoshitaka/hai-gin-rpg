// Shared performance tracks sampled against one externally supplied clock.
const channels=['emotion','expression','blink','gaze','body','gesture'];
export function createPerformancePlayer({timeline,clock,apply,lipsync}){
 const tracks=Object.fromEntries(channels.map(k=>[k,[...(timeline.tracks?.[k]??[])].sort((a,b)=>a.time-b.time)]));
 const previous=new Map();
 for(const track of Object.values(tracks))for(const key of track)if(!Number.isFinite(key.time)||key.time<0)throw new Error('Invalid performance key time');
 function sample(track,t){
  let lo=0,hi=track.length-1,i=-1;
  while(lo<=hi){const m=(lo+hi)>>1;if(track[m].time<=t){i=m;lo=m+1;}else hi=m-1;}
  if(i<0)return null;
  const a=track[i],b=track[i+1];
  if(a.interpolate==='linear'&&b&&typeof a.value==='number'&&typeof b.value==='number'&&b.time>a.time)return a.value+(b.value-a.value)*Math.min(1,(t-a.time)/(b.time-a.time));
  return a.value;
 }
 function update(){
  const t=clock();if(!Number.isFinite(t)||t<0)return;
  if(Number.isFinite(timeline.duration)&&t>=timeline.duration){reset();return;}
  for(const k of channels){const value=sample(tracks[k],t);const signature=JSON.stringify(value);if(previous.get(k)!==signature){apply(k,value);previous.set(k,signature);}}
  lipsync?.update();
 }
 function reset(){for(const k of channels){if(previous.has(k))apply(k,null);}previous.clear();lipsync?.reset();}
 return {update,reset,dispose(){reset();lipsync?.dispose();}};
}
