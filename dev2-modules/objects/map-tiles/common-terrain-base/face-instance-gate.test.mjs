import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveApprovedFaceInstances} from './face-instance-gate.mjs';
const instance=[{assetId:'grass',face:'top',position:[0,.02,0]}];
const base={id:'grass',approved:true,photorealApproved:true,active:true,placementReady:true,status:'approved',modelAvailability:'verified',model:'map-tiles/glb/grass.glb'};
test('unknown vegetation stays unrenderable',()=>{const [x]=resolveApprovedFaceInstances(instance,{items:[]});assert.equal(x.renderable,false);});
test('candidate and temporary approvals cannot render',()=>{for(const changes of [{approved:false},{photorealApproved:false},{active:false},{placementReady:false},{status:'candidate'},{modelAvailability:'missing'}]){const [x]=resolveApprovedFaceInstances(instance,{items:[{...base,...changes}]});assert.equal(x.renderable,false);}});
test('verified approved registered GLB may render',()=>{const [x]=resolveApprovedFaceInstances(instance,{items:[base]});assert.equal(x.renderable,true);assert.equal(x.modelPath,base.model);});
test('unsafe path blocked',()=>{for(const model of ['../secret.glb','https://evil.example/a.glb','map-tiles/glb/../../bad.glb']){const [x]=resolveApprovedFaceInstances(instance,{items:[{...base,model}]});assert.equal(x.renderable,false);}});
