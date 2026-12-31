import test from 'node:test';
import assert from 'node:assert/strict';
import {createRoadVegetationClearance} from '../dev2/ui/road-vegetation-clearance.mjs';
const road={id:'r',widthM:4,guardrailPitchM:2,centerline:[{x:0,z:0},{x:20,z:0}]};
test('nearby vegetation remains excluded',()=>assert.equal(createRoadVegetationClearance({coordinateSystem:'WORLD_XZ_METERS',roads:[road]}).isExcluded(10,1),true));
test('extreme query radius rejects before distance overflow',()=>assert.throws(()=>createRoadVegetationClearance({coordinateSystem:'WORLD_XZ_METERS',roads:[road]}).isExcluded(10,0,1e308),/TREE_CLEARANCE_QUERY_BUDGET_EXCEEDED/));
