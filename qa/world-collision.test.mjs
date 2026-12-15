import test from 'node:test';
import assert from 'node:assert/strict';
import {buildChunk,meshHeight,elevation} from '../src/world-heightfield.mjs';
import {treeObstacleDistance,canWalk} from '../src/world-collision.mjs';
const layout={continents:[{centerKm:[0,0],radiusKm:[1.375,1.1]}]};
const craters=[{x:126,z:53,radius:9,depth:4}];
test('high resolution damaged chunk matches normal resolution along shared edge',()=>{const a=buildChunk(layout,0,0,craters,128),b=buildChunk(layout,1,0,craters,32);for(let z=0;z<=128;z++)assert.ok(Math.abs(meshHeight(a,128,z)-meshHeight(b,128,z))<1e-5);assert.ok(meshHeight(a,126,53)<elevation(layout,126,53)-3.99);assert.equal(a.positions.length,129*129*3);assert.ok(a.normals.every(Number.isFinite));});
test('standing and fallen trunk colliders',()=>{assert.ok(treeObstacleDistance({x:0,z:0,scale:1},.2,0)<0);assert.ok(treeObstacleDistance({x:0,z:0,scale:1,yaw:0,type:'oak',fallen:true},-2,0)<0);});
