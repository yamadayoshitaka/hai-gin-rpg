export function validateRoadMaster(road,registries={}){
 if(!road?.id||!Array.isArray(road.centerline)||road.centerline.length<2||!(road.widthM>0))throw Error('invalid road');
 const check=(id,ids)=>{if(!Array.isArray(ids)||!ids.includes(id))throw Error('unregistered master: '+id)};
 check(road.id,registries.registeredRoadIds);check(road.surfaceId,registries.registeredSurfaceIds);
 for(const id of road.layer3ObjectIds||[])check(id,registries.registeredObjectIds);
 if(registries.production&&road.approved!==true)throw Error('not approved');
 return {productionReady:road.approved===true};
}
