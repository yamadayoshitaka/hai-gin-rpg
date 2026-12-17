// Product master audio assignment. Explicit references always win.
const exact={
 'arch-assembly-shop':'bgm_shop','arch-assembly-inn':'bgm_house','arch-assembly-church':'bgm_temple','arch-assembly-manor':'bgm_house',
 'arch-assembly-royal-hearth':'object:fireplace','arch-assembly-city-gate':'door','arch-assembly-chest':'door',
 'arch-assembly-portcullis':'metal','arch-assembly-lift-winch':'metal','arch-assembly-well-winch':'wood'
};
export function suggestObjectAudio(object){
 const current=object.profileRefs?.audio;
 if(current&&current!=='none')return {profile:current,reason:'explicit'};
 if(Object.hasOwn(exact,object.id))return {profile:exact[object.id],reason:'purpose'};
 if(object.destructible){
  const material=String(object.material??'');
  const type=/wood|timber/.test(material)?'wood':/iron|metal/.test(material)?'metal':/glass/.test(material)?'glass':'generic';
  return {profile:'material:'+type,reason:'destructible-impact'};
 }
 return {profile:'none',reason:'no-independent-audio'};
}
export function auditObjectAudio(objects,registry){
 const seen=new Set(),duplicates=[],missing=[],suggestions=[];
 for(const o of objects){
  if(seen.has(o.id))duplicates.push(o.id);seen.add(o.id);
  const result=suggestObjectAudio(o);
  if(result.profile!=='none'&&!Object.hasOwn(registry.classes??{},result.profile))missing.push({id:o.id,profile:result.profile});
  if(result.reason!=='explicit'&&result.profile!=='none')suggestions.push({id:o.id,...result});
 }
 return {total:objects.length,duplicates:[...new Set(duplicates)],missing,suggestions};
}
