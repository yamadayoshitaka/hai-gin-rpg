import test from 'node:test';
import assert from 'node:assert/strict';
import {createRoadVegetationClearance} from '../dev2/ui/road-vegetation-clearance.mjs';
const road={id:'r1',widthM:4,guardrailPitchM:2,centerline:[{x:0,z:0},{x:10,z:0}]};
const network=roads=>({coordinateSystem:'WORLD_XZ_METERS',roads});
test('registered finite road remains queryable',()=>{
 const index=createRoadVegetationClearance(network([road]));
 assert.equal(index.isExcluded(5,0),true);
 assert.equal(index.isExcluded(5,100),false);
});
test('malformed null roads fail with canonical validation error',()=>{
 assert.throws(()=>createRoadVegetationClearance(network([null])),/INVALID_REGISTERED_ROAD/);
});
test('malformed null vertices fail with coordinate validation error',()=>{
 assert.throws(()=>createRoadVegetationClearance(network([{...road,centerline:[null,{x:10,z:0}]}])),/INVALID_ROAD_COORDINATE/);
});
test('nonfinite dimensions cannot corrupt spatial grid',()=>{
 for(const field of ['widthM','guardrailPitchM'])
  assert.throws(()=>createRoadVegetationClearance(network([{...road,[field]:Infinity}])),/INVALID_REGISTERED_ROAD/);
});
