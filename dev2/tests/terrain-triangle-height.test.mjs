import test from 'node:test';
import assert from 'node:assert/strict';
import {createTerrainTriangleHeight} from '../ui/terrain-triangle-height.mjs';
test('support height matches the actual NW-SW-NE and SW-SE-NE mesh triangles',()=>{
 const heights=new Map([['0,0',0],['1,0',10],['0,1',20],['1,1',40]]);
 const sample=createTerrainTriangleHeight((x,z)=>heights.get(x+','+z),1,1,1,1);
 assert.equal(sample(0,0),0);
 assert.equal(sample(1,0),10);
 assert.equal(sample(0,1),20);
 assert.equal(sample(1,1),40);
 assert.equal(sample(.25,.25),7.5);
 assert.equal(sample(.75,.75),32.5);
 assert.equal(sample(.5,.5),15);
});
test('shared cell boundary and out of world',()=>{
 const sample=createTerrainTriangleHeight((x,z)=>x+z,1,2,1,2);
 assert.equal(sample(1,.25),1.25);
 assert.throws(()=>sample(-.01,0),RangeError);
 assert.throws(()=>sample(2.01,0),RangeError);
});
