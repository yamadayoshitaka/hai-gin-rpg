import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {roadJunctions,guardrailClearsJunction,guardrailClearsOtherRoadCorridors} from '../dev2/ui/road-junction-guardrail.mjs';
const roads=JSON.parse(readFileSync(new URL('../dev2/erindor-stage-road-network.json',import.meta.url),'utf8')).roads;
const viewer=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
test('canonical roads expose shared endpoint and crossing junctions',()=>{
 const junctions=roadJunctions(roads);
 assert.ok(junctions.length>0);
 assert.ok(junctions.some(p=>Math.hypot(p.x-5248,p.z-2432)<.5));
 assert.ok(junctions.every(p=>Number.isFinite(p.x)&&Number.isFinite(p.z)));
});
test('crossing and T-junction guardrails have an open 5m passage',()=>{
 const cross=roadJunctions([{id:'a',centerline:[{x:-20,z:0},{x:20,z:0}]},{id:'b',centerline:[{x:0,z:-20},{x:0,z:20}]}]);
 assert.deepEqual(cross,[{x:0,z:0}]);
 assert.equal(guardrailClearsJunction({x:1,z:2},cross),false);
 assert.equal(guardrailClearsJunction({x:8,z:2},cross),true);
 const tee=roadJunctions([{id:'a',centerline:[{x:-20,z:0},{x:20,z:0}]},{id:'b',centerline:[{x:0,z:0},{x:0,z:20}]}]);
 assert.equal(tee.length,1);
});
test('viewer excludes guardrails before instancing and before collision registration',()=>{
 assert.match(viewer,/const junctions=roadJunctions\(network\.roads\)/);
 assert.match(viewer,/if\(!guardrailClearsJunction\(\{x:gx,z:gz\},junctions,Math\.max\(5,road\.widthM\*\.95\)\)\)continue/);
 const exclude=viewer.indexOf('if(!guardrailClearsJunction('),add=viewer.indexOf('guardrailCandidates.push(');
 assert.ok(exclude>0&&exclude<add);
 assert.match(viewer,/const selected=guardrailCandidates\.filter/);
});

test('other road corridor removes crossing rails even without exact centerline intersection',()=>{
 const network=[
  {id:'main',widthM:7,centerline:[{x:-30,z:0},{x:30,z:0}]},
  {id:'branch',widthM:7,centerline:[{x:0,z:2},{x:0,z:30}]}
 ];
 assert.equal(guardrailClearsOtherRoadCorridors({x:0,z:4},'main',network),false);
 assert.equal(guardrailClearsOtherRoadCorridors({x:20,z:4},'main',network),true);
 assert.equal(guardrailClearsOtherRoadCorridors({x:0,z:4},'branch',network),false);
 assert.match(viewer,/guardrailClearsOtherRoadCorridors\(\{x:gx,z:gz\},road\.id,network\.roads\)/);
});
