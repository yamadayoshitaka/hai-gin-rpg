import test from 'node:test';
import assert from 'node:assert/strict';
import {classifyCoastalTerrain} from '../dev2/ui/terrain-coast-profile.mjs';
test('overflowed coastline water depth is rejected',()=>assert.throws(()=>classifyCoastalTerrain(()=>-1e308,1e308,0,0),/invalid coastline water depth/));
test('normal coastline depth stays finite',()=>assert.equal(classifyCoastalTerrain(()=>-3,0,0,0).waterDepthM,3));
