import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {assignSectorStage} from '../dev2/ui/instance-audio-editor.mjs';
const bindings={continent:{instanceId:'ERINDOR_CONTINENT'},stages:[{instanceId:'ERINDOR_COAST',kind:'stage'}],objectInstances:[]};
test('sector stage mapping only accepts canonical sector IDs and registered stage instances',()=>{
 const next=assignSectorStage(bindings,'sector-1','ERINDOR_COAST',['sector-1']);
 assert.equal(next.sectorStages['sector-1'],'ERINDOR_COAST');
 assert.equal(bindings.sectorStages,undefined);
 assert.throws(()=>assignSectorStage(bindings,'unknown','ERINDOR_COAST',['sector-1']),/未登録区画/);
 assert.throws(()=>assignSectorStage(bindings,'sector-1','unknown',['sector-1']),/未登録ステージ/);
});
test('3D BGM uses explicit stage and otherwise continent, never geographic guesses',()=>{
 const viewer=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(viewer,/bindings\.sectorStages\?\.\[sector\]/);
 assert.match(viewer,/resolver\.bgm\(stageId\|\|bindings\.continent\.instanceId\)/);
});
