import test from 'node:test';
import assert from 'node:assert/strict';
import {classifyCoastalTerrain} from '../dev2/ui/terrain-coast-profile.mjs';
test('coast probe rejects overflowed diameter rather than treating slope as flat',()=>assert.throws(()=>classifyCoastalTerrain(()=>0,0,0,0,{probeM:1e308}),/invalid coastline probe diameter/));
test('ordinary flat coast remains walkable',()=>assert.equal(classifyCoastalTerrain(()=>0,0,0,0).walkable,true));
