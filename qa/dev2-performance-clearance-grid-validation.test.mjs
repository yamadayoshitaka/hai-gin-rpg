import test from 'node:test';
import assert from 'node:assert/strict';
import {createRoadVegetationClearance} from '../dev2/ui/road-vegetation-clearance.mjs';
const network={coordinateSystem:'WORLD_XZ_METERS',roads:[{id:'r',widthM:4,guardrailPitchM:2,centerline:[{x:0,z:0},{x:20,z:0}]}]};
test('unsafe query grid coordinates fail closed',()=>{
 const index=createRoadVegetationClearance(network);
 assert.throws(()=>index.isExcluded(Number.MAX_VALUE,0),/INVALID_TREE_CLEARANCE_GRID/);
});
