import test from 'node:test';
import assert from 'node:assert/strict';
import {createRoadVegetationClearance} from '../dev2/ui/road-vegetation-clearance.mjs';
const make=(a,b)=>({coordinateSystem:'WORLD_XZ_METERS',roads:[{id:'road',widthM:4,guardrailPitchM:2,centerline:[{x:a,z:0},{x:b,z:0}]}]});
test('unbounded road spatial index is rejected before allocation',()=>assert.throws(()=>createRoadVegetationClearance(make(0,1e8)),/ROAD_SPATIAL_INDEX_BUDGET_EXCEEDED/));
test('ordinary road is indexed and giant query rejected',()=>{
 const c=createRoadVegetationClearance(make(0,100));
 assert.equal(c.isExcluded(50,0),true);
 assert.throws(()=>c.isExcluded(50,0,1e9),/TREE_CLEARANCE_QUERY_BUDGET_EXCEEDED/);
});
