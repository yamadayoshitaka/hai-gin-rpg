// Authored friendly actors are never bound to the combat or enemy AI systems.
export function placeFieldNpcs(bank,map,p,{heightAt,canPlace=()=>true}={}){
 if(!p)return [];
 const [ox,oz]=map.continentOrigin??[0,0],t=p.tileSize;
 const result=(bank?.stageId===map.stageId?bank.npcs:[]).flatMap(n=>{
  const x=n.position[0]-ox,z=n.position[2]-oz,ix=Math.floor(x/t),iz=Math.floor(z/t);
  if(ix<0||iz<0||ix>=p.width||iz>=p.height||!p.collision[iz*p.width+ix])return [];
  const y=heightAt(p,x/t,z/t);if(!Number.isFinite(y)||!canPlace(x,y,z,.32))return [];
  return [{...n,position:[x,y,z],npc:true,yaw:Math.PI,speed:0,alive:true}];
 });
 const template=bank?.npcs?.[0];if(!template)return result;
 for(const b of p.buildings?.placements??[]){if(!/house/i.test(b.objectId??''))continue;const def=p.buildings.definitions?.[b.objectId];const rooms=(def?.mapFeatures??[]).filter(f=>f.type==='room'&&Array.isArray(f.position));for(const f of rooms.slice(0,2)){const [a,h,c]=f.position,k=b.scale??1,co=Math.cos(b.yaw??0),si=Math.sin(b.yaw??0),x=b.position[0]+k*(co*a+si*c),y=b.position[1]+k*h,z=b.position[2]+k*(-si*a+co*c);if(![x,y,z].every(Number.isFinite)||!canPlace(x,y,z,.32)||result.some(n=>Math.hypot(n.position[0]-x,n.position[1]-y,n.position[2]-z)<1.5))continue;result.push({...template,id:b.id+'-resident-'+rooms.indexOf(f),name:'住人（仮）',position:[x,y,z],npc:true,yaw:Math.PI,speed:0,alive:true});}}
 return result;
}
export function nearestFieldNpc(npcs,x,y,z,radius=2.8){return npcs.map(n=>({n,d:Math.hypot(n.position[0]-x,n.position[1]-y,n.position[2]-z)})).filter(q=>q.d<=radius).sort((a,b)=>a.d-b.d)[0]?.n??null;}
export function speakFieldNpc(line,speech=globalThis.speechSynthesis,Utterance=globalThis.SpeechSynthesisUtterance){
 if(!speech||!Utterance||!line?.reading)return false;
 const voice=speech.getVoices().find(v=>/^ja(?:-|_)/i.test(v.lang)||v.lang==='ja');if(!voice)return false;
 speech.cancel();const u=new Utterance(line.reading);u.lang='ja-JP';u.voice=voice;speech.speak(u);return true;
}
