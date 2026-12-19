// Authored friendly actors are never bound to the combat or enemy AI systems.
export function placeFieldNpcs(bank,map,p,{heightAt,canPlace=()=>true}={}){
 if(bank?.stageId!==map.stageId||!p)return [];
 const [ox,oz]=map.continentOrigin??[0,0],t=p.tileSize;
 return bank.npcs.flatMap(n=>{
  const x=n.position[0]-ox,z=n.position[2]-oz,ix=Math.floor(x/t),iz=Math.floor(z/t);
  if(ix<0||iz<0||ix>=p.width||iz>=p.height||!p.collision[iz*p.width+ix])return [];
  const y=heightAt(p,x/t,z/t);if(!Number.isFinite(y)||!canPlace(x,y,z,.32))return [];
  return [{...n,position:[x,y,z],npc:true,yaw:Math.PI,speed:0,alive:true}];
 });
}
export function nearestFieldNpc(npcs,x,y,z,radius=2.8){return npcs.map(n=>({n,d:Math.hypot(n.position[0]-x,n.position[1]-y,n.position[2]-z)})).filter(q=>q.d<=radius).sort((a,b)=>a.d-b.d)[0]?.n??null;}
export function speakFieldNpc(line,speech=globalThis.speechSynthesis,Utterance=globalThis.SpeechSynthesisUtterance){
 if(!speech||!Utterance||!line?.reading)return false;
 const voice=speech.getVoices().find(v=>/^ja(?:-|_)/i.test(v.lang)||v.lang==='ja');if(!voice)return false;
 speech.cancel();const u=new Utterance(line.reading);u.lang='ja-JP';u.voice=voice;speech.speak(u);return true;
}
