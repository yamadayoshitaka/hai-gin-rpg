import test from 'node:test';import assert from 'node:assert/strict';import {fitGuardrailTemplate} from './road-glb-fit.mjs';
class Vec{constructor(x=0,y=0,z=0){this.x=x;this.y=y;this.z=z}}
class Group{constructor(){this.children=[];this.scale={setScalar:n=>this.scalar=n}}add(x){this.children.push(x)}}
class Box{setFromObject(x){this.x=x;this.min={y:2};return this}isEmpty(){return false}getSize(){return new Vec(4,2,1)}getCenter(){return new Vec(1,3,2)}}
const THREE={Box3:Box,Vector3:Vec,Group};
test('fits GLB base to zero and clamps rail span to 2.4m',()=>{const model={position:{x:0,y:0,z:0},updateMatrixWorld(){}};const f=fitGuardrailTemplate(model,THREE);assert.equal(f.localSpanAxis,'x');assert.equal(f.scale,.6);assert.equal(f.estimatedSpanM,2.4);assert.equal(model.position.y,-2);assert.equal(model.position.x,-1);assert.equal(f.template.children[0],model);assert.equal(f.provisional,true)});
test('invalid arguments fail closed',()=>{assert.throws(()=>fitGuardrailTemplate(null,THREE),/invalid/);assert.throws(()=>fitGuardrailTemplate({updateMatrixWorld(){}},THREE,{pitchM:0}),/invalid/)});
