import {buildingCollision,buildingGround,buildingBlocked,buildingPlacementTransform} from './map-studio-buildings.mjs';
// Authored friendly actors are never bound to the combat or enemy AI systems.
export function placeFieldNpcs(bank,map,p,{heightAt,canPlace=()=>true,groundAt=null}={}){
 if(!p)return [];
 const [ox,oz]=map.continentOrigin??[0,0],t=p.tileSize;
 const result=(bank?.stageId===map.stageId?bank.npcs:[]).flatMap(n=>{
  const x=n.position[0]-ox,z=n.position[2]-oz,ix=Math.floor(x/t),iz=Math.floor(z/t);
  if(ix<0||iz<0||ix>=p.width||iz>=p.height||!p.collision[iz*p.width+ix])return [];
  const terrain=heightAt(p,x/t,z/t),hint=Number.isFinite(n.position[1])?n.position[1]:terrain,y=groundAt?.(x,z,hint)??terrain;if(!Number.isFinite(y)||!canPlace(x,y,z,.32))return [];
  return [{...n,position:[x,y,z],npc:true,yaw:Math.PI,speed:0,alive:true}];
 });
 const template=bank?.npcs?.[0];if(!template)return result;
 // Resolve actual room floors and keep generated residents inside authored room bounds.
 for(const b of p.buildings?.placements??[]){
  if(!/house/i.test(b.objectId??''))continue;
  const def=p.buildings.definitions?.[b.objectId];if(!def)continue;
  const rooms=(def.mapFeatures??[]).filter(f=>f.type==='room'&&Array.isArray(f.position));
  const parts=buildingCollision({definitions:p.buildings.definitions,placements:[b]});
  const transform=buildingPlacementTransform(b);
  for(const [i,f] of rooms.slice(0,2).entries()){
   const center=transform(...f.position),corners=f.corners?.map(c=>transform(...c)),candidates=[center];
   if(corners?.length===4){
    // Compiled corner order: (-x,-z), (-x,+z), (+x,-z), (+x,+z).
    const [a,q,r]=corners,ux=r[0]-a[0],uz=r[2]-a[2],vx=q[0]-a[0],vz=q[2]-a[2];
    const uLen=Math.hypot(ux,uz),vLen=Math.hypot(vx,vz);
    if(uLen<.64||vLen<.64)continue;
    const mu=.32/uLen,mv=.32/vLen;
    for(const u of [.25,.5,.75,mu,1-mu])for(const v of [.25,.5,.75,mv,1-mv]){
     if(u<mu||u>1-mu||v<mv||v>1-mv)continue;
     candidates.push([a[0]+u*ux+v*vx,center[1],a[2]+u*uz+v*vz]);
    }
    candidates.sort((a,b)=>Math.hypot(a[0]-center[0],a[2]-center[2])-Math.hypot(b[0]-center[0],b[2]-center[2]));
   }
   for(const [x,y,z] of candidates){
    const ix=Math.floor(x/t),iz=Math.floor(z/t);
    if(![x,y,z].every(Number.isFinite)||ix<0||iz<0||ix>=p.width||iz>=p.height||!p.collision[iz*p.width+ix])continue;
    const floor=buildingGround(parts,x,z,-Infinity,y);
    if(!Number.isFinite(floor)||Math.abs(floor-y)>.35)continue;
    const runtimeFloor=groundAt?groundAt(x,z,y):floor;
    if(!Number.isFinite(runtimeFloor)||Math.abs(runtimeFloor-floor)>.05||buildingBlocked(parts,x,z,floor,.32,1.75)||!canPlace(x,floor,z,.32)||result.some(n=>Math.hypot(n.position[0]-x,n.position[1]-floor,n.position[2]-z)<1.5))continue;
    result.push({...template,id:b.id+'-resident-'+i,name:'住人（仮）',occupation:'resident',personality:undefined,lines:[{text:'ここが私の家だよ。',reading:'ここがわたしのいえだよ。'}],position:[x,floor,z],npc:true,yaw:Math.PI,speed:0,alive:true});break;
   }
  }
 }
 return result;
}
export function nearestFieldNpc(npcs,x,y,z,radius=2.8){return npcs.map(n=>({n,d:Math.hypot(n.position[0]-x,n.position[1]-y,n.position[2]-z)})).filter(q=>q.d<=radius).sort((a,b)=>a.d-b.d)[0]?.n??null;}
export function speakFieldNpc(line,speech=globalThis.speechSynthesis,Utterance=globalThis.SpeechSynthesisUtterance){
 if(!speech||!Utterance||!line?.reading)return false;
 const voice=speech.getVoices().find(v=>/^ja(?:-|_)/i.test(v.lang)||v.lang==='ja');if(!voice)return false;
 speech.cancel();const u=new Utterance(line.reading);u.lang='ja-JP';u.voice=voice;speech.speak(u);return true;
}

export const NPC_PERSONALITIES=Object.freeze({cheerful:{ambient:['今日もいい日だね！','街が賑やかね。'],greeting:['こんにちは、旅人さん！']},quiet:{ambient:['静かだな。'],greeting:['何か用か？']},worried:{ambient:['最近は物騒だな。'],greeting:['外では気をつけて。']},jovial:{ambient:['今夜は酒場だ！'],greeting:['元気にしてるかい？']},serious:{ambient:['そろそろ仕事の時間だ。'],greeting:['何かお困りですか？']},impatient:{ambient:['忙しいな、まったく。'],greeting:['手短に頼むよ。']},kind:{ambient:['皆が無事だといいね。'],greeting:['道案内しましょうか？']},proud:{ambient:['立派な街だろう。'],greeting:['何の用だね？']}});
export function npcPersonality(n){const keys=Object.keys(NPC_PERSONALITIES);let h=0;for(const c of String(n.id??''))h=(Math.imul(h,31)+c.charCodeAt(0))>>>0;return NPC_PERSONALITIES[n.personality]??NPC_PERSONALITIES[keys[h%keys.length]];}
export function npcPersonalityLine(n,kind='ambient',index=0){const p=npcPersonality(n),lines=p[kind]??p.greeting;const text=lines[Math.abs(Math.trunc(index))%lines.length];return {text,reading:text};}

export function npcContextLine(n,{hour=12,weather='clear',index=0}={}){const role=n.occupation??n.job??'';const roles={merchant:'今日は何を仕入れようか。',guard:'異常なし。巡回を続けよう。',resident:'家の片付けをしないとな。',cook:'そろそろ食事の支度だ。',artisan:'道具の手入れをしないと。',soldier:'昔はここも静かだった。',scholar:'古い記録を調べている。',shopper:'今日は何を買おうか。',traveler:'次の街道を確かめよう。'};if(index%3===0&&roles[role])return roles[role];if(index%3===1&&weather==='rain')return '雨が降ってきたな。';if(index%3===1&&(hour>=20||hour<5))return 'もう夜か。';return npcPersonalityLine(n,'ambient',index).text;}
