import test from 'node:test';
import assert from 'node:assert/strict';
import {assignInstanceBgm,assignSectorStage} from '../dev2/ui/instance-audio-editor.mjs';

const master={tracks:[{id:'cc0-track',licenseVerified:true,commercialUse:true,redistributionAllowed:true}]};
const bindings={continent:{instanceId:'continent'},stages:[{instanceId:'stage-1',kind:'stage'}],objectInstances:[{instanceId:'tree-1'}],sectorStages:{}};

test('BGM assignment changes exactly one registered instance without mutating canonical input',()=>{
 const updated=assignInstanceBgm(bindings,'tree-1','cc0-track',master);
 assert.equal(updated.objectInstances[0].bgmId,'cc0-track');
 assert.equal(bindings.objectInstances[0].bgmId,undefined);
});
test('duplicate instance identifiers cannot silently route BGM to wrong stage',()=>{
 const duplicate={...bindings,objectInstances:[{instanceId:'stage-1'}]};
 assert.throws(()=>assignInstanceBgm(duplicate,'stage-1','cc0-track',master),/インスタンスID重複/);
});
test('duplicate stage identifiers cannot silently bind a sector',()=>{
 const duplicate={...bindings,stages:[...bindings.stages,{instanceId:'stage-1',kind:'stage'}]};
 assert.throws(()=>assignSectorStage(duplicate,'sector-1','stage-1',['sector-1']),/未登録または重複ステージ/);
});
test('unapproved BGM remains prohibited',()=>{
 assert.throws(()=>assignInstanceBgm(bindings,'tree-1','missing',master),/未承認・未登録BGM/);
});
