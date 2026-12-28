import test from 'node:test';
import assert from 'node:assert/strict';
import {terrainScenePlan,applyTerrainScenePlan,assertTerrainDimensions} from './terrain-scene-binding.mjs';
import {FACES} from './face-layer-runtime.mjs';
const dimensionsM={width:4,depth:4,height:1};
const evaluated={dimensionsM,faces:Object.fromEntries(FACES.map(face=>[face,[]]))};
test('scene plan covers all six independent faces',()=>{
 const plan=terrainScenePlan(evaluated);
 assert.deepEqual(Object.keys(plan.colors),FACES);
});
test('face-specific materials are cloned before changing',()=>{
 const shared={clone(){return {color:{setRGB(...values){this.values=values;}},needsUpdate:false};}};
 const nodes=FACES.map(face=>({isMesh:true,name:'face_'+face,material:shared}));
 const scene={traverse(fn){nodes.forEach(fn);}};
 assert.equal(applyTerrainScenePlan(scene,terrainScenePlan(evaluated)).length,6);
 assert.ok(nodes.every(node=>node.material!==shared));
 assert.notEqual(nodes[0].material,nodes[1].material);
});
test('missing face fails rather than silently hiding broken GLB',()=>{
 const scene={traverse(fn){fn({isMesh:true,name:'face_top',material:{clone(){return {color:{setRGB(){} }}};}});}};
 assert.throws(()=>applyTerrainScenePlan(scene,terrainScenePlan(evaluated)),/missing terrain face/);
});
test('2D dimensions must match loaded GLB bounds',()=>{
 const bounds={min:{x:-2,y:-1,z:-2},max:{x:2,y:0,z:2}};
 assert.equal(assertTerrainDimensions(bounds,dimensionsM),true);
 assert.throws(()=>assertTerrainDimensions(bounds,{...dimensionsM,width:5}),/dimensions differ/);
});
