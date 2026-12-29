import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {stepGroundVertical} from '../ui/terrain-capsule-physics.mjs';
const bases=JSON.parse(readFileSync(new URL('../erindor-natural-base-placements.json',import.meta.url),'utf8'));
test('layer-3 tree density is 10x in registered 2D canonical placements',()=>{
 let count=0,sites=0;
 for(const base of bases.basePlacements)for(const site of base.surfaceObjectPlacements||[]){
  if(!/^NATURE_TREE_/.test(site.assetId))continue;
  assert.equal(site.densityRevision,'forest-10x-v1');
  assert.ok(Number.isInteger(site.countCandidates)&&site.countCandidates>=1&&site.countCandidates<=10000);
  count+=site.countCandidates;sites++;
 }
 assert.equal(sites,3010);
 assert.equal(count,47700);
});
test('capsule never integrates further below terrain after a fall',()=>{
 const r=stepGroundVertical({y:9,velocity:-12,fallStartY:14,supportY:10,dt:1/30,hp:100});
 assert.equal(r.y,10);assert.equal(r.velocity,0);assert.equal(r.hp,82);assert.equal(r.landed,true);
});
test('standing below terrain is resolved without fake fall damage',()=>{
 const r=stepGroundVertical({y:9,velocity:0,fallStartY:null,supportY:10,dt:1/30,hp:100});
 assert.equal(r.y,10);assert.equal(r.hp,100);
});
test('mobile vitals and radar have distinct layout bands',()=>{
 const html=readFileSync(new URL('../erindor-walk-prototype.html',import.meta.url),'utf8');
 assert.match(html,/#radar-panel\{top:158px\}/);
 assert.match(html,/#game-vitals\{left:auto;right:8px/);
});
