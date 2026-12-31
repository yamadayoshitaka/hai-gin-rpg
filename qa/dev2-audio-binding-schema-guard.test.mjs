import test from 'node:test';
import assert from 'node:assert/strict';
import {assignInstanceBgm,assignSectorStage} from '../dev2/ui/instance-audio-editor.mjs';
const track={id:'a',licenseVerified:true,commercialUse:true,redistributionAllowed:true};
test('BGM binding rejects malformed canonical arrays',()=>{
 for(const bindings of [null,{}, {continent:{instanceId:'x'},stages:null,objectInstances:[]}])
  assert.throws(()=>assignInstanceBgm(bindings,'x','a',{tracks:[track]}),/音源割当正本形式不正/);
});
test('stage assignment rejects malformed bindings and ignores null stage entries',()=>{
 assert.throws(()=>assignSectorStage({},'sector','stage',['sector']),/音源割当正本形式不正/);
 assert.equal(assignSectorStage({stages:[null,{instanceId:'stage',kind:'stage'}]},'sector','stage',['sector']).sectorStages.sector,'stage');
});
