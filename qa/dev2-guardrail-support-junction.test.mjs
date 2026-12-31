import {test} from 'node:test';
import assert from 'node:assert/strict';
import {guardrailSupportHeight} from '../dev2/ui/guardrail-terrain-support.mjs';
import {roadJunctions,guardrailClearsJunction,guardrailClearsOtherRoadCorridors} from '../dev2/ui/road-junction-guardrail.mjs';

test('guardrail support samples center and both ends without floating above cliffs',()=>{
 assert.equal(guardrailSupportHeight(()=>2,0,0,1,0),2);
 assert.equal(guardrailSupportHeight((x)=>2+x*.25,0,0,1,0),2.3);
 assert.equal(guardrailSupportHeight((x)=>2+x*10,0,0,1,0),2.65);
 assert.equal(guardrailSupportHeight((x)=>2+x*.25,0,0,0,2),2);
});
test('guardrail support fails closed on non-finite terrain or tangent',()=>{
 assert.throws(()=>guardrailSupportHeight(()=>Infinity,0,0,1,0),/INVALID_TERRAIN_SUPPORT_HEIGHT/);
 assert.throws(()=>guardrailSupportHeight(()=>2,0,0,0,0),/INVALID_GUARDRAIL_TANGENT/);
 assert.throws(()=>guardrailSupportHeight(()=>2,0,0,1,0,-1),/INVALID_GUARDRAIL_SUPPORT/);
});
test('road junction clears rails around crossing but preserves distant rails',()=>{
 const roads=[
 {id:'east',widthM:4,centerline:[{x:-20,z:0},{x:20,z:0}]},
 {id:'north',widthM:4,centerline:[{x:0,z:-20},{x:0,z:20}]}
 ];
 const junctions=roadJunctions(roads);
 assert.equal(junctions.length,1);
 assert.deepEqual(junctions[0],{x:0,z:0});
 assert.equal(guardrailClearsJunction({x:1,z:0},junctions),false);
 assert.equal(guardrailClearsJunction({x:12,z:0},junctions),true);
 assert.equal(guardrailClearsOtherRoadCorridors({x:0,z:3},'east',roads),false);
 assert.equal(guardrailClearsOtherRoadCorridors({x:15,z:3},'east',roads),true);
});
test('parallel overlapping road corridor excludes rails even without crossing junction',()=>{
 const roads=[
 {id:'a',widthM:4,centerline:[{x:0,z:0},{x:20,z:0}]},
 {id:'b',widthM:4,centerline:[{x:0,z:3},{x:20,z:3}]}
 ];
 assert.equal(roadJunctions(roads).length,0);
 assert.equal(guardrailClearsOtherRoadCorridors({x:10,z:0},'a',roads),false);
 assert.equal(guardrailClearsOtherRoadCorridors({x:10,z:20},'a',roads),true);
});
