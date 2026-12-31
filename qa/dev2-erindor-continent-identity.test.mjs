import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {ERINDOR_CONTINENT_ID,ERINDOR_SECTOR_COUNT,validateErindorIdentity} from '../dev2/objects/base-map-identity.mjs';

const read=path=>JSON.parse(readFileSync(new URL('../'+path,import.meta.url),'utf8'));
const world=read('dev2/erindor-natural-base-placements.json');
const sectors=read('dev2/erindor-800-sectors.json');
const bindings=read('dev2/objects/instance-audio-bindings.json');

test('one registered Erindor ID connects saved 2D continent to registered audio instance and 800 sectors',()=>{
 assert.equal(ERINDOR_CONTINENT_ID,'ERINDOR_CONTINENT');
 assert.equal(ERINDOR_SECTOR_COUNT,800);
 assert.deepEqual(validateErindorIdentity(world,sectors,bindings),{
  continentId:ERINDOR_CONTINENT_ID,sectorCount:800,
  worldSource:'dev2/erindor-natural-base-placements.json',
  regionCount:new Set(sectors.sectors.map(s=>s.region)).size
 });
});

test('unknown continent or altered sector master never silently migrates into Erindor',()=>{
 assert.throws(()=>validateErindorIdentity(world,sectors,{...bindings,continent:{...bindings.continent,instanceId:'UNREGISTERED'}}),/INVALID_ERINDOR_CONTINENT_ID/);
 assert.throws(()=>validateErindorIdentity({...world,continentBaseShape:{}},sectors,bindings),/INVALID_ERINDOR_CANONICAL_CONTINENT/);
 assert.throws(()=>validateErindorIdentity(world,{sectors:sectors.sectors.slice(1)},bindings),/INVALID_ERINDOR_CANONICAL_CONTINENT/);
 assert.throws(()=>validateErindorIdentity(world,{sectors:[sectors.sectors[0],...sectors.sectors.slice(0,799)]},bindings),/INVALID_ERINDOR_SECTOR_ID/);
});
