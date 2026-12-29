import test from 'node:test';import assert from 'node:assert/strict';import {createTerrainHeightSampler} from './terrain-height-sampler.mjs';
const world={columns:2,rows:2,sectorSize:256};
const grid={sharedVertexGrid:{width:3,height:3,heightsM:[[0,10,20],[10,20,30],[20,30,40]]}};
test('samples terrain in canonical world metres and shared boundaries continuously',()=>{const h=createTerrainHeightSampler(grid,world);assert.equal(h(0,0),0);assert.equal(h(256,256),20);assert.equal(h(128,128),10);assert.equal(h(512,512),40);assert.ok(Math.abs(h(256-0.001,128)-h(256+0.001,128))<0.001)});
test('rejects malformed heightfield, invalid points, and NaN',()=>{assert.throws(()=>createTerrainHeightSampler({sharedVertexGrid:{width:3,height:3,heightsM:[[0]]}},world),/dimensions|heights/);const h=createTerrainHeightSampler(grid,world);assert.throws(()=>h(-1,0),/outside/);assert.throws(()=>h(NaN,1),/outside/)});
