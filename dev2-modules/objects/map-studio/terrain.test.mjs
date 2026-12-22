import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';import {terrainMesh,placementTransform} from './terrain.mjs';
const {tiles}=JSON.parse(readFileSync(new URL('./tiles.json',import.meta.url)));
assert.equal(tiles.length,10);for(const tile of tiles){const m=terrainMesh(tile,2,2);assert(m.vertices.every(Number.isFinite));assert(m.indices.every(i=>Number.isInteger(i)&&i>=0&&i<m.vertices.length/3));assert.equal(m.indices.length%3,0);assert.equal(m.walkable,tile.walkable);}
assert.throws(()=>terrainMesh(tiles[0],NaN));assert.deepEqual(placementTransform({x:0,z:0,rotation:90},{width:1,cellSizeM:2,cells:[{height:3}]}),{position:[1,3,1],rotationY:-Math.PI/2});console.log('terrain tests passed');
