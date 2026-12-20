const base=new URL('../../data/map-studio/',import.meta.url);
const priorities={start:2,attack:1,guard:1,hit:2,critical:3,victory:4,dead:5};
export function createFieldDialogue({bank,show=()=>{},hide=()=>{},audioFactory=url=>new Audio(url),now=()=>performance.now(),baseUrl=base,onError=()=>{}}){
 const counters=new Map(),last=new Map();let active=null,expires=0,pauseAt=0,paused=false;
 function stop(){if(active){active.audio?.pause();active=null;}hide();expires=0;}
 function emit(event){
  if(paused)return false;const time=now(),lines=bank.lines.filter(x=>x.event===event);
  if(!lines.length||time-(last.get(event)??-Infinity)<(event==='attack'?1300:900))return false;
  if(active&&time<expires&&(priorities[event]??0)<(priorities[active.event]??0))return false;
  stop();const index=counters.get(event)??0,line=lines[index%lines.length];counters.set(event,index+1);last.set(event,time);
  expires=time+Math.max(1800,Math.min(4000,line.text.length*130));show(line.text,line.reading);
  const entry={event,audio:null};active=entry;if(line.subtitleOnly===true)return true;
  try{if(!/^product-voices\/[a-f0-9]{16}\.wav$/.test(line.file))throw Error('Unregistered voice path');entry.audio=audioFactory(new URL(line.file,baseUrl).href);entry.audio.volume=.74;
    entry.audio.addEventListener?.('loadedmetadata',()=>{if(active===entry&&Number.isFinite(entry.audio.duration))expires=Math.max(expires,time+entry.audio.duration*1000+300);},{once:true});
    Promise.resolve(entry.audio.play()).catch(onError);
  }catch(e){onError(e);}
  return true;
 }
 function tick(){if(!paused&&active&&now()>=expires)stop();}
 function setPaused(value){value=!!value;if(value===paused)return;paused=value;if(value){pauseAt=now();active?.audio?.pause();}else if(active){expires+=now()-pauseAt;if(!active.audio?.ended)Promise.resolve(active.audio?.play()).catch(onError);}}
 return {emit,tick,setPaused,stop,get credit(){return bank.credit;}};
}
export async function loadFieldDialogue(options={}){const response=await fetch(new URL('field-voices.json',base));if(!response.ok)throw Error('Field voice bank '+response.status);const bank=await response.json();return createFieldDialogue({...options,bank});}
