import test from 'node:test';
import assert from 'node:assert/strict';
import {validateRoadMaster} from '../dev2/objects/map-tiles/road-master-gate.mjs';
const road={id:'ROAD_001',widthM:5,surfaceId:'ERD_SURFACE_GRASSLAND',centerline:[{x:0,z:0},{x:10,z:0}],layer3ObjectIds:['FENCE_001'],approved:false};
const registries={registeredRoadIds:['ROAD_001'],registeredSurfaceIds:['ERD_SURFACE_GRASSLAND'],registeredObjectIds:['FENCE_001']};
test('registered provisional road validates but cannot enter production',()=>{assert.equal(validateRoadMaster(road,registries).productionReady,false);assert.throws(()=>validateRoadMaster(road,{...registries,production:true}),/not approved/)});
test('unknown road, material or fence IDs fail closed',()=>{for(const key of ['registeredRoadIds','registeredSurfaceIds','registeredObjectIds'])assert.throws(()=>validateRoadMaster(road,{...registries,[key]:[]}),/unregistered/)});
test('approved road with registered references passes',()=>assert.equal(validateRoadMaster({...road,approved:true},{...registries,production:true}).productionReady,true));
