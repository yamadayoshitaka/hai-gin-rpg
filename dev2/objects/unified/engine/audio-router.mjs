import {materialClass} from './physics-core.mjs';
export const ASSET_IDS=['kenney_impact_impactWood_medium_000','kenney_impact_impactWood_heavy_000','kenney_impact_impactMetal_medium_000','kenney_impact_impactGlass_medium_000','kenney_impact_impactSoft_medium_000','kenney_impact_impactGeneric_light_000','kenney_impact_footstep_wood_000','kenney_impact_footstep_concrete_000','kenney_impact_footstep_carpet_000','kenney_rpg_doorOpen_1','kenney_rpg_doorClose_1','kenney_rpg_metalLatch'];
export function chooseSound(e){
 const cat=materialClass(e.materialId),floor=materialClass(e.contactMaterialId);
 if(e.eventId==='door_open')return 'kenney_rpg_doorOpen_1';
 if(e.eventId==='door_close')return 'kenney_rpg_doorClose_1';
 if(e.eventId==='drag_loop')return floor==='WOOD'?'kenney_impact_footstep_wood_000':floor==='FABRIC'?'kenney_impact_footstep_carpet_000':'kenney_impact_footstep_concrete_000';
 if(e.eventId==='burn_loop'||e.eventId==='burn_stop'||e.eventId==='drag_end')return null;
 if(e.eventId==='lift')return 'kenney_rpg_metalLatch';
 if(cat==='WOOD')return e.energyJ>12||['part_break','assembly_collapse','burn_collapse'].includes(e.eventId)?'kenney_impact_impactWood_heavy_000':'kenney_impact_impactWood_medium_000';
 return {METAL:'kenney_impact_impactMetal_medium_000',GLASS:'kenney_impact_impactGlass_medium_000',FABRIC:'kenney_impact_impactSoft_medium_000',STONE:'kenney_impact_impactGeneric_light_000'}[cat];
}
export function createAudio(registry,{base,AudioCtor=globalThis.Audio,notify=()=>{}}){
 const voices=new Set();let enabled=false,last=0,ctx,burn;
 const stop=()=>{if(burn){burn.stop();burn.disconnect();burn=null;}};
 return {async enable(){enabled=true;try{ctx??=new AudioContext();await ctx.resume();}catch{}notify('音声有効');},get enabled(){return enabled},play(e){
  if(!enabled)return;
  if(e.eventId==='burn_stop'||e.eventId==='burn_collapse')stop();
  // Original procedural fire noise (not prerecorded fire); no copyrighted track.
  if(e.eventId==='burn_loop'&&ctx&&!burn){const b=ctx.createBuffer(1,ctx.sampleRate*2,ctx.sampleRate),raw=b.getChannelData(0);let state=0;for(let i=0;i<raw.length;i++){state=.93*state+.07*(Math.random()*2-1);raw[i]=state*.12;}burn=ctx.createBufferSource();burn.buffer=b;burn.loop=true;burn.connect(ctx.destination);burn.start();return;}
  const id=e.soundId||chooseSound(e);if(!id)return;
  const a=registry[id];if(!a?.licenseVerified||!a.redistributionAllowed||!a.url){notify('未登録音源 '+id);return;}
  if(e.eventId==='drag_loop'&&Date.now()-last<210)return;last=Date.now();
  if(voices.size>=12)return;const audio=new AudioCtor(new URL(a.url,base).href);audio.volume=Math.min(.9,.22+Math.sqrt(Math.max(0,e.energyJ||0))*.11);voices.add(audio);
  const done=()=>voices.delete(audio);audio.addEventListener('ended',done,{once:true});audio.addEventListener('error',done,{once:true});audio.play().then(()=>notify('再生: '+id)).catch(err=>{done();notify('再生失敗: '+err.message)});
 },playId(soundId,eventId='action_start'){if(typeof soundId!=='string'||!ASSET_IDS.includes(soundId)){notify('未登録音源ID '+soundId);return;}this.play({eventId,soundId,energyJ:1});},dispose(){stop();for(const a of voices)a.pause();voices.clear();ctx?.close();}};
}
