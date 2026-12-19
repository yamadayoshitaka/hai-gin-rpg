import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {buildWorldOverviewTerrain} from '../src/world-overview-terrain.mjs';
import {createWorldOverviewMovement} from '../src/world-overview-movement.mjs';
const terrain=JSON.parse(fs.readFileSync(new URL('../data/map-studio/chapter-01-eryndor-terrain.json',import.meta.url),'utf8'));
test('overview mesh retains grid bounds and valid indices',()=>{const g=terrain.grid,m=buildWorldOverviewTerrain(terrain);assert.equal(m.triangleCount,(g.columns-1)*(g.rows-1)*2);assert(m.positions.every(Number.isFinite));assert(m.indices.every(i=>i<m.positions.length/3));const low=buildWorldOverviewTerrain(terrain,{stride:3});assert(low.triangleCount<m.triangleCount);assert.equal(low.positions.at(-1),m.positions.at(-1));});
test('movement rejects outside continent and pending transitions',()=>{let position=[terrain.bounds.maxX,0],pending=null;const session={snapshot:()=>({type:'world',position,pending}),updatePosition:p=>{position=p;}};const movement=createWorldOverviewMovement(terrain,session);assert.deepEqual(movement.tick(1,0,.1),position);pending={};assert.deepEqual(movement.tick(-1,0,.1),position);});
