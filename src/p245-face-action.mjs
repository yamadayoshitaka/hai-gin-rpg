// P245 facial action blending, independent of Three.js.
export const EMOTIONS=['joy','anger','sad','fun'];
export const VOWELS=['A','I','U','E','O'];
export const clamp01=x=>Math.max(0,Math.min(1,Number(x)||0));
export function emotionTarget(emotion,level){return EMOTIONS.includes(emotion)?emotion+(level==='mid'?'_mid':level==='strong'?'_strong':''):null;}
export function cueWeights(cues,time,strength=1){
 const out=Object.fromEntries(VOWELS.map(k=>[k,0]));const width=.055;
 if(!Number.isFinite(time)||time<0||!cues.length||time>=cues.at(-1).end)return out;
 for(const c of cues){
  if(!VOWELS.includes(c.key))continue;
  if(time<c.start-width||time>c.end+width)continue;
  const w=Math.min(clamp01((time-c.start+width)/width),clamp01((c.end+width-time)/width));
  out[c.key]=Math.max(out[c.key],w);
 }
 const sum=Object.values(out).reduce((a,b)=>a+b,0);const gain=clamp01(strength)/Math.max(1,sum);
 for(const k of VOWELS)out[k]*=gain;
 return out;
}
export function emotionGain(weights){return 1-.55*clamp01(Object.values(weights).reduce((a,b)=>a+b,0));}
export function smoothWeights(previous,key,strength,dt){
 const a=1-Math.exp(-Math.max(0,dt)/.045);const w={};
 for(const k of VOWELS)w[k]=clamp01(previous[k]||0)*(1-a)+(k===key?clamp01(strength):0)*a;
 return w;
}
