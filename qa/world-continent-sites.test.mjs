import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {continentSites,validateContinentSites} from '../src/world-continent-sites.mjs';
import {coastDistance,waterSample} from '../src/world-heightfield.mjs';
const atlas=JSON.parse(fs.readFileSync(new URL('../design/silver-reign/eryndor-locations.json',import.meta.url))),layout=JSON.parse(fs.readFileSync(new URL('../design/silver-reign/world-tile-layout.json',import.meta.url)));
test('all 35 map destinations including existing royal capital; reuse four authored candidates',()=>{const s=continentSites(atlas,layout);assert.ok(validateContinentSites(s,atlas));assert.equal(s.length,34);assert.equal(s.filter(q=>q.reuse).length,4);assert.equal(s.filter(q=>q.type==='capital').length,6);for(const type of ['town','cave','dungeon','tower'])assert.equal(s.filter(q=>q.type===type).length,7);});
test('regional footprints avoid overlaps, existing capital and wet land',()=>{const s=continentSites(atlas,layout);for(const [i,q] of s.entries()){const [a,b,c,d]=q.bounds;for(const p of s.slice(i+1)){const [e,f,g,h]=p.bounds;assert.ok(b<=e||f<=a||d<=g||h<=c,q.id+' '+p.id);}for(let x=a;x<=b+.001;x+=(b-a)/6)for(let z=c;z<=d+.001;z+=(d-c)/6){assert.ok(coastDistance(layout,x,z)<=.96,q.id);assert.ok(waterSample(layout,x,z).depth<=0,q.id);}}});
