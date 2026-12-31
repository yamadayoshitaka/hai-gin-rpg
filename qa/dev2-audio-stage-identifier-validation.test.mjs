import test from 'node:test';
import assert from 'node:assert/strict';
import {assignSectorStage} from '../dev2/ui/instance-audio-editor.mjs';
const bindings={stages:[{instanceId:'stage',kind:'stage'}]};
test('valid stage assignment retains canonical ID',()=>assert.equal(assignSectorStage(bindings,'s','stage',['s']).sectorStages.s,'stage'));
test('invalid stage and sector IDs fail closed',()=>{
 assert.throws(()=>assignSectorStage(bindings,'','stage',['']),/未登録区画/);
 assert.throws(()=>assignSectorStage(bindings,'s','',['s']),/未登録ステージ/);
});
