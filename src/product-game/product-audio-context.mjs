// Adapt product map placement IDs to shared audio contexts, independent of rendering.
const xyz=p=>Array.isArray(p)?{x:p[0],y:p[1],z:p[2]}:p;
const valid=p=>p&&[p.x,p.y,p.z].every(Number.isFinite);
export function createProductAudioContext(master){
 const objects=new Map(master.objects.map(o=>[o.id,o]));
 if(objects.size!==master.objects.length)throw Error('Duplicate product object ID');
 function context(placement){
  const o=objects.get(placement?.objectId);
  if(!o)return null;
  return {category:'object',classId:o.profileRefs?.audio==='none'?undefined:o.profileRefs?.audio,masterId:o.id,instanceId:placement.id};
 }
 function snapshot({placements=[],buildingInstanceId,areaBgmId,roomBgmId,playerPosition,cameraRight,combat,weatherAudio=[],areaAudio=[]}={}){
  const listener=xyz(playerPosition),nearbyAudioObjects=[];
  let building;
  for(const p of placements){
   const c=context(p);if(!c||!p.id)continue;
   const profile=p.bgmId??c.classId??'';
   if(p.id===buildingInstanceId&&profile.startsWith('bgm_'))building={bgmId:profile};
   if(!profile.startsWith('object:'))continue;
   const position=xyz(p.position);if(!valid(position)||!valid(listener)||Math.hypot(position.x-listener.x,position.y-listener.y,position.z-listener.z)>=25)continue;
   nearbyAudioObjects.push({...c,event:profile.slice(7),position,maxDistance:25});
  }
  return {area:{bgmId:areaBgmId},building,room:{bgmId:roomBgmId},player:{position:listener},camera:{right:xyz(cameraRight)},combat,weatherAudio,areaAudio,nearbyAudioObjects};
 }
 return {context,snapshot};
}
