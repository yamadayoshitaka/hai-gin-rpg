import test from 'node:test';
import assert from 'node:assert/strict';
import {terrainPatchBase} from './erindor-terrain-base.mjs';

test('2x2 cells use 9 shared top vertices, no duplicated internal walls',()=>{
 const p=terrainPatchBase([[10,10,10],[10,11,10],[10,10,10]]);
 assert.equal(p.columns,2);
 assert.equal(p.rows,2);
 assert.equal(p.surfaceIndices.length,24);
 assert.equal(p.positions.length/3,9+8+1);
 assert.equal(p.boundaryIndices.length,8*6);
 assert.equal(p.bottomIndices.length,8*3);
 assert.equal(p.collision.indices.length,p.indices.length);
 assert.equal(p.vertexHeightM(1,1),11);
});
test('one cell produces 4 top vertices and a closed base',()=>{
 const p=terrainPatchBase([[0,0],[0,0]]);
 assert.equal(p.surfaceIndices.length,6);
 assert.equal(p.boundaryIndices.length,24);
 assert.equal(p.bottomIndices.length,12);
 assert.equal(p.positions.length/3,9);
});
test('open base only contains surface triangles',()=>{
 const p=terrainPatchBase([[0,1],[1,2]],{includeBottom:false});
 assert.equal(p.positions.length/3,4);
 assert.equal(p.indices.length,6);
});
test('invalid terrain data fails closed',()=>{
 assert.throws(()=>terrainPatchBase([[0,0],[0]]),TypeError);
 assert.throws(()=>terrainPatchBase([[0,NaN],[0,0]]),TypeError);
 assert.throws(()=>terrainPatchBase([[0,0],[0,0]],{bottomM:1}),RangeError);
});
