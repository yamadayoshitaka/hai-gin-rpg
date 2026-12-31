import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {resolveSectorBgm} from '../dev2/ui/sector-audio-runtime.mjs';
import {assignSectorStage} from '../dev2/ui/instance-audio-editor.mjs';

const read=path=>JSON.parse(readFileSync(new URL('../'+path,import.meta.url),'utf8'));
const master=read('dev2/objects/bgm-master.json');
const bindings=read('dev2/objects/instance-audio-bindings.json');
const sectors=read('dev2/erindor-800-sectors.json').sectors.map(s=>s.id);

test('canonical continent track switches only after explicit registered sector-stage assignment',()=>{
 const target='ERD-L-0382',unassigned='ERD-L-0383';
 assert.ok(sectors.includes(target)&&sectors.includes(unassigned));
 const inherited=resolveSectorBgm({bindings,master,sectorId:target,knownSectorIds:sectors});
 assert.equal(inherited.audio.id,'BGM_FIELD');
 const coast=assignSectorStage(bindings,target,'ERINDOR_COAST',sectors);
 assert.equal(bindings.sectorStages,undefined,'no hidden stage write to canonical master');
 assert.equal(resolveSectorBgm({bindings:coast,master,sectorId:target,knownSectorIds:sectors}).audio.id,'BGM_COAST');
 assert.equal(resolveSectorBgm({bindings:coast,master,sectorId:unassigned,knownSectorIds:sectors}).audio.id,'BGM_FIELD');
 const snow=assignSectorStage(coast,target,'ERINDOR_SNOW',sectors);
 assert.equal(resolveSectorBgm({bindings:snow,master,sectorId:target,knownSectorIds:sectors}).audio.id,'BGM_SNOW');
 assert.equal(resolveSectorBgm({bindings:coast,master,sectorId:target,knownSectorIds:sectors}).audio.id,'BGM_COAST','old immutable selection remains stable');
});

test('invalid stage mapping never guesses BGM based on geography or ignores licensing',()=>{
 assert.throws(()=>assignSectorStage(bindings,'ERD-NOT-REGISTERED','ERINDOR_COAST',sectors),/未登録区画/);
 assert.throws(()=>assignSectorStage(bindings,'ERD-L-0382','INVALID_STAGE',sectors),/未登録ステージ/);
 const wrong={...bindings,sectorStages:{'ERD-L-0382':'INVALID_STAGE'}};
 assert.throws(()=>resolveSectorBgm({bindings:wrong,master,sectorId:'ERD-L-0382',knownSectorIds:sectors}),/unregistered stage/);
 const media=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(media,/document\.addEventListener\('visibilitychange'/);
 assert.match(media,/window\.addEventListener\('pagehide'/);
 assert.match(media,/audioGeneration/);
});
