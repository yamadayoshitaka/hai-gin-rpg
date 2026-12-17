export function validateDialogueMasters({characters={},dialogues={},audioRegistry={}}={}){
 const errors=[];
 const object=v=>v!==null&&typeof v==='object'&&!Array.isArray(v);
 const has=(o,k)=>Object.hasOwn(o??{},k);
 const voice=(v,path)=>{
  if(v===undefined)return;
  if(!object(v)){errors.push(path+' must be an object');return;}
  for(const [key,min,max] of [['pitch',0,2],['rate',0.1,10],['volume',0,1]]){
   if(v[key]!==undefined&&(!Number.isFinite(v[key])||v[key]<min||v[key]>max))errors.push(path+'.'+key+' out of range');
  }
  for(const key of ['name','voiceURI'])if(v[key]!==undefined&&typeof v[key]!=='string')errors.push(path+'.'+key+' must be a string');
 };
 for(const [id,c] of Object.entries(characters)){
  if(!object(c)){errors.push('characters.'+id+' invalid');continue;}
  if(c.audioClassId&&!has(audioRegistry.classes,c.audioClassId))errors.push('characters.'+id+' unknown audio class');
  if(c.audioMasterId&&!has(audioRegistry.masters,c.audioMasterId))errors.push('characters.'+id+' unknown audio master');
 }
 for(const [id,d] of Object.entries(dialogues)){
  const path='dialogues.'+id;
  if(!object(d)){errors.push(path+' invalid');continue;}
  if(d.characterId&&!has(characters,d.characterId))errors.push(path+' unknown character');
  for(const key of ['text','reading'])if(typeof d[key]!=='string'||!d[key].trim())errors.push(path+'.'+key+' required');
  voice(d.voice,path+'.voice');
 }
 for(const group of ['categoriesDefaults','classes','masters','instances'])for(const [id,p] of Object.entries(audioRegistry[group]??{})){
  if(!object(p)){errors.push(group+'.'+id+' invalid');continue;}
  voice(p.voice,group+'.'+id+'.voice');
 }
 return {valid:errors.length===0,errors};
}
