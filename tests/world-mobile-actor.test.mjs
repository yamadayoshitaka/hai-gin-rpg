import test from 'node:test';
import assert from 'node:assert/strict';
import {clusterActor,ACTOR_BUDGET,animateMobileGeometry} from '../src/world-mobile-actor.mjs';
test('clustering merges vertices, deduplicates triangles, preserves valid indices and color',()=>{
 const p={mesh:{},positions:new Float32Array([0,0,0,1,0,0,0,1,0,.001,0,0]),color:[.2,.4,.6],indices:[0,1,2,3,1,2,0,3,1]};
 const out=clusterActor([p],.1);assert.equal(out.index.length,3);assert.equal(out.refs.length,3);assert.equal(out.colors.length,9);assert(out.index.every(i=>i<out.refs.length));assert.equal(ACTOR_BUDGET.player,24000);assert.equal(ACTOR_BUDGET.enemy,3500);
});
test('baked animation updates interpolated positions and normals',()=>{
 const attr=()=>({array:new Float32Array(3),needsUpdate:false});const g={attributes:{position:attr(),normal:attr()}},tier={animations:{walk:{duration:1,frames:[{pos:[0,0,0],normal:[1,0,0]},{pos:[2,0,0],normal:[0,1,0]}]}}};
 animateMobileGeometry(g,tier,'walk',.25);assert.deepEqual([...g.attributes.position.array],[1,0,0]);assert(g.attributes.position.needsUpdate);assert.deepEqual([...g.attributes.normal.array],[.5,.5,0]);
});
