import test from 'node:test';
import assert from 'node:assert/strict';
import {createRoadVegetationClearance} from '../dev2/ui/road-vegetation-clearance.mjs';
const network=road=>({coordinateSystem:'WORLD_XZ_METERS',roads:[road]});
test('overflowed road segment length is rejected before spatial index allocation',()=>{
 const road={id:'large',widthM:4,guardrailPitchM:2,centerline:[{x:-1e200,z:0},{x:1e200,z:0}]};
 assert.throws(()=>createRoadVegetationClearance(network(road)),/INVALID_ROAD_SEGMENT_EXTENT/);
});
