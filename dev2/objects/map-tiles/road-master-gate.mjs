// Road master gate: geometry and asset IDs are data, never implicit 3D objects.
export function validateRoadMaster(road,{registeredRoadIds,registeredSurfaceIds,registeredObjectIds,production=false}={}){
 if(!road||typeof road.id!=='string'||!road.id||!Array.isArray(road.centerline)||road.centerline.length<2)throw Error('invalid road master');
 if(!Number.isFinite(road.widthM)||road.widthM<=0)throw Error('invalid road width');
 if(!Array.isArray(registeredRoadIds)||!registeredRoadIds.includes(road.id))throw Error('unregistered road master ID');
 if(!Array.isArray(registeredSurfaceIds)||!registeredSurfaceIds.includes(road.surfaceId))throw Error('unregistered road surface ID');
 if(!Array.isArray(registeredObjectIds))throw Error('object registry required');
 const objects=road.layer3ObjectIds??[];
 if(!Array.isArray(objects)||objects.some(id=>!registeredObjectIds.includes(id)))throw Error('unregistered layer-3 object');
 if(production&&road.approved!==true)throw Error('road not approved for production');
 for(const p of road.centerline)if(!Number.isFinite(p.x)||!Number.isFinite(p.z))throw Error('invalid centerline');
 return {id:road.id,surfaceId:road.surfaceId,layer3ObjectIds:[...objects],productionReady:road.approved===true};
}
