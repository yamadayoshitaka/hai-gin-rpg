import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
test('forest 3D renderer uses shared layer 3 registered vegetation and distance LOD',()=>{
 assert.match(html,/buildRegisteredVegetation/);
 assert.match(html,/resolveForestTrunks/);
 assert.match(html,/erindor-natural-base-placements\.json/);
});
