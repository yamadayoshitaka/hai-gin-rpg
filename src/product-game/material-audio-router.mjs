import {resolveAudioProfile} from './audio-profile-resolver.mjs';
const surfaces={grass:'grass',snow:'snow',wood:'wood',carpet:'carpet',concrete:'concrete',stone:'concrete'};
const materials={wood:'wood',plank:'plank',metal:'metal',iron:'metal',steel:'metal',glass:'glass',plate:'plate',tin:'tin',bell:'bell',human:'punch',flesh:'punch',soft:'soft',stone:'generic',generic:'generic',mining:'mining'};
const strengths={weak:'Light',light:'Light',medium:'Medium',strong:'Heavy',heavy:'Heavy',special:'Heavy'};
const key=value=>String(value??'').trim().toLowerCase();
const lookup=(table,value)=>Object.hasOwn(table,key(value))?table[key(value)]:undefined;
export function createMaterialAudioRouter({registry,engine}){
 const defined=(context,event)=>resolveAudioProfile(registry,context).events[event];
 async function tryEvents(context,events){
  for(const event of events){
   const entry=defined(context,event);
   if(entry===null||entry===false||entry?.disabled)return {handled:true,played:false};
   if(entry!==undefined&&await engine.playEvent(context,event))return {handled:true,played:true};
  }
  return {handled:false,played:false};
 }
 async function footstep(context={},surface){
  const base={...context,category:context.category??'human'};
  const type=lookup(surfaces,surface);
  if(type){
   const result=await tryEvents({...base,classId:'surface:'+type},['footstep']);
   if(result.handled)return result.played;
  }
  return (await tryEvents(base,['footstep'])).played;
 }
 async function impact(context={},material,strength='medium'){
  const type=lookup(materials,material)??'generic';
  const level=lookup(strengths,strength)??'Medium';
  const order={Light:['Light','Medium','Heavy'],Medium:['Medium','Light','Heavy'],Heavy:['Heavy','Medium','Light']}[level];
  const events=[...order.map(x=>'impact'+x),'impact'];
  const base={...context,category:context.category??'object'};
  const result=await tryEvents({...base,classId:'material:'+type},events);
  if(result.handled)return result.played;
  if(type==='generic')return false;
  return (await tryEvents({...base,classId:'material:generic'},events)).played;
 }
 return {footstep,impact};
}
