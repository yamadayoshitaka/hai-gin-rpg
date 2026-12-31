import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
test('bare 3D entry routes to canonical 2D sector selector',()=>{
 assert.match(html,/if\(!new URLSearchParams\(location\.search\)\.get\('sector'\)\)/);
 assert.match(html,/new URL\('\.\/base-placement-2d\.html',location\.href\)/);
 assert.match(html,/location\.replace\(destination\.href\)/);
});
test('3D entry retains selected sector validation',()=>{
 assert.match(html,/all\.basePlacements\.find\(x=>x\.sectorId===sector\)/);
 assert.match(html,/if\(!b\)throw Error\('存在しない区画ID:/);
});
