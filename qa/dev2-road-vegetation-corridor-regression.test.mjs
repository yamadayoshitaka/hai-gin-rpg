import test from 'node:test';
import assert from 'node:assert/strict';
import {createRoadVegetationClearance} from '../dev2/ui/road-vegetation-clearance.mjs';

const network={coordinateSystem:'WORLD_XZ_METERS',roads:[
 {id:'east-west',widthM:6,guardrailPitchM:2,centerline:[{x:0,z:0},{x:128,z:0}]},
 {id:'north-south',widthM:6,guardrailPitchM:2,centerline:[{x:64,z:-64},{x:64,z:64}]}
]};

test('road and junction exclude canopy and trunk at segment interiors and endpoints',()=>{
 const clearance=createRoadVegetationClearance(network,{cellSizeM:16});
 assert.equal(clearance.roadCount,2);
 assert.equal(clearance.segmentCount,2);
 for(const [x,z] of [[0,0],[128,0],[64,0],[64,-64],[64,64],[32,2],[66,32]])
  assert.equal(clearance.isExcluded(x,z),true,`road point ${x},${z}`);
 for(const [x,z] of [[32,25],[100,25],[90,40]])
  assert.equal(clearance.isExcluded(x,z),false,`clear point ${x},${z}`);
});

test('extra trunk radius extends corridor across multiple spatial hash cells',()=>{
 const clearance=createRoadVegetationClearance(network,{cellSizeM:8});
 assert.equal(clearance.isExcluded(32,20),false);
 assert.equal(clearance.isExcluded(32,20,14),true);
 assert.equal(clearance.isExcluded(32,35,14),false);
});

test('clearance rejects invalid network, coordinates and query radii',()=>{
 assert.throws(()=>createRoadVegetationClearance({roads:[]}),/INVALID_CANONICAL_ROAD_NETWORK/);
 assert.throws(()=>createRoadVegetationClearance(network,{cellSizeM:0}),/INVALID_ROAD_CLEARANCE_BUDGET/);
 const clearance=createRoadVegetationClearance(network);
 for(const args of [[NaN,0],[0,Infinity],[0,0,-1]])
  assert.throws(()=>clearance.isExcluded(...args),/INVALID_TREE_CLEARANCE_POINT/);
});

test('nonfinite road width or guardrail pitch fails closed',()=>{
 for(const [field,value] of [['widthM',Infinity],['widthM',NaN],['guardrailPitchM',Infinity],['guardrailPitchM',NaN]]){
  const invalid={...network,roads:[{...network.roads[0],[field]:value}]};
  assert.throws(()=>createRoadVegetationClearance(invalid),/INVALID_REGISTERED_ROAD/,field);
 }
});
