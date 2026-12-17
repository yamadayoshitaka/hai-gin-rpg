export function createJapaneseSpeechAdapter({synthesis=globalThis.speechSynthesis,Utterance=globalThis.SpeechSynthesisUtterance}={}){
 const clamp=(v,min,max,fallback)=>Number.isFinite(v)?Math.max(min,Math.min(max,v)):fallback;
 function speak({text,reading,voice={}}){
  if(!synthesis||!Utterance)return Promise.reject(new Error('Speech synthesis unavailable'));
  const phrase=reading||text;
  if(!phrase)return Promise.resolve(false);
  return new Promise((resolve,reject)=>{
   const utterance=new Utterance(phrase);
   utterance.lang='ja-JP';
   const voices=synthesis.getVoices().filter(v=>/^ja(?:-|$)/i.test(v.lang));
   const selected=voices.find(v=>voice.voiceURI&&v.voiceURI===voice.voiceURI)||voices.find(v=>voice.name&&v.name===voice.name)||voices.find(v=>v.default)||voices[0];
   if(selected)utterance.voice=selected;
   utterance.pitch=clamp(voice.pitch,0,2,1);
   utterance.rate=clamp(voice.rate,0.1,10,1);
   utterance.volume=clamp(voice.volume,0,1,1);
   utterance.onend=()=>resolve(true);
   utterance.onerror=e=>reject(new Error(e.error||'Speech synthesis failed'));
   synthesis.speak(utterance);
  });
 }
 return {speak,stop:()=>synthesis?.cancel(),available:()=>Boolean(synthesis&&Utterance)};
}
