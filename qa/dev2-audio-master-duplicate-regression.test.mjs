import test from 'node:test';
import assert from 'node:assert/strict';
import {assignInstanceBgm} from '../dev2/ui/instance-audio-editor.mjs';
const bindings={continent:{instanceId:'world',kind:'continent'},stages:[],objectInstances:[]};
const track={id:'bgm1',licenseVerified:true,commercialUse:true,redistributionAllowed:true};
test('unique approved BGM is assignable',()=>assert.equal(assignInstanceBgm(bindings,'world','bgm1',{tracks:[track]}).continent.bgmId,'bgm1'));
test('duplicate master track IDs are rejected even if approved',()=>assert.throws(()=>assignInstanceBgm(bindings,'world','bgm1',{tracks:[track,{...track}]}),/未承認・未登録BGM/));
