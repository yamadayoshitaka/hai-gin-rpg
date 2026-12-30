import test from 'node:test';
import assert from 'node:assert/strict';
import {resolveLayer3FaceMasterInstances as resolve} from '../dev2/objects/map-tiles/common-terrain-base/layer3-face-master-resolver.mjs';
const object={id:'GRASS',status:'candidate',temporaryApproval:true,placementReady:true,approved:false,active:false,requiresMotion:true,candidateModel:'map-tiles/common-terrain-base/test.glb'};
const base={registry:{items:[object]},instances:[{assetId:'GRASS',x:1,z:2,face:'top',layerId:'third'}]};
test('unassigned wind motion blocks even provisional layer3 face',()=>{const r=resolve(base)[0];assert.equal(r.placeable2D,false);assert.equal(r.masterValidated,false)});
test('verified registered wind action permits provisional 2D but not formal 3D',()=>{const r=resolve({...base,instances:[{...base.instances[0],actionIds:['WIND_ACTION']}],motionRegistry:[{id:'WIND_CLIP',glbPath:'motions/wind.glb',verified:true}],actionRegistry:[{id:'WIND_ACTION',motionIds:['WIND_CLIP']} ]})[0];assert.equal(r.masterValidated,true);assert.equal(r.placeable2D,true);assert.equal(r.renderable,false);assert.equal(r.approval,'provisional')});
test('unregistered object remains blocked',()=>{const r=resolve({...base,instances:[{...base.instances[0],assetId:'MISSING'}]})[0];assert.equal(r.placeable2D,false)});
