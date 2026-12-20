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
 for(const b of p.buildings?.placements??[]){if(!/house/i.test(b.objectId??''))continue;const def=p.buildings.definitions?.[b.objectId];const rooms=(def?.mapFeatures??[]).filter(f=>f.type==='room'&&Array.isArray(f.position));for(const f of rooms.slice(0,2)){const [a,h,c]=f.position,k=b.scale??1,co=Math.cos(b.yaw??0),si=Math.sin(b.yaw??0);for(const [dx,dz] of [[0,0],[.7,0],[-.7,0],[0,.7],[0,-.7],[.7,.7],[-.7,-.7]]){const x=b.position[0]+k*(co*(a+dx)+si*(c+dz)),y=b.position[1]+k*h,z=b.position[2]+k*(-si*(a+dx)+co*(c+dz));const floor=groundAt?.(x,z,y)??y;if(![x,y,z,floor].every(Number.isFinite)||Math.abs(floor-y)>.35||!canPlace(x,floor,z,.32)||result.some(n=>Math.hypot(n.position[0]-x,n.position[1]-floor,n.position[2]-z)<1.5))continue;result.push({...template,id:b.id+'-resident-'+rooms.indexOf(f),name:'住人（仮）',occupation:'resident',personality:undefined,lines:[{text:'ここが私の家だよ。',reading:'ここがわたしのいえだよ。'}],position:[x,floor,z],npc:true,yaw:Math.PI,speed:0,alive:true});break;}}}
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
