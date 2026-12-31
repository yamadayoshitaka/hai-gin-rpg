import test from 'node:test';
import assert from 'node:assert/strict';
import {assignSectorStage} from '../dev2/ui/instance-audio-editor.mjs';
const bindings={stages:[{instanceId:'stage',kind:'stage'}]};
test('sector-stage binding rejects dangerous object property keys',()=>{
 for(const sectorId of ['__proto__','prototype','constructor'])
  assert.throws(()=>assignSectorStage(bindings,sectorId,'stage',[sectorId]),/未登録区画/);
});
test('ordinary sector key remains assignable',()=>assert.equal(assignSectorStage(bindings,'ERD_001','stage',['ERD_001']).sectorStages.ERD_001,'stage'));
