// Audio-clock-driven viseme playback; only configured mouth morphs are written.
export function createLipsyncPlayer({audio,timeline,setMorph, morphMap={a:'mouth_a',i:'mouth_i',u:'mouth_u',e:'mouth_e',o:'mouth_o',closed:'mouth_closed'}}){
 const segments=timeline.segments??[];
 const names=[...new Set(Object.values(morphMap).filter(Boolean))];
 const weights=Object.fromEntries(names.map(n=>[n,0]));
 function apply(shape,next,mix){
  for(const name of names)weights[name]=0;
  if(morphMap[shape])weights[morphMap[shape]]+=1-mix;
  if(morphMap[next])weights[morphMap[next]]+=mix;
  for(const name of names)setMorph(name,weights[name]);
 }
 function reset(){apply('closed','closed',0);}
 function update(){
  const t=audio.currentTime;
  if(audio.ended||!Number.isFinite(t)||t>=timeline.duration||!segments.length){reset();return;}
  let lo=0,hi=segments.length-1,index=-1;
  while(lo<=hi){const mid=(lo+hi)>>1,s=segments[mid];if(t<s.start)hi=mid-1;else if(t>=s.end)lo=mid+1;else{index=mid;break;}}
  if(index<0){reset();return;}
  const s=segments[index],next=segments[index+1]?.viseme??'closed';
  const transition=Math.min(Math.max(0,timeline.transitionSeconds??0.035),s.end-s.start);
  const mix=transition>0?Math.max(0,Math.min(1,(t-s.end+transition)/transition)):0;
  apply(s.viseme,next,mix);
 }
 audio.addEventListener('ended',reset);audio.addEventListener('seeked',update);
 return {update,reset,dispose(){audio.removeEventListener('ended',reset);audio.removeEventListener('seeked',update);reset();}};
}
