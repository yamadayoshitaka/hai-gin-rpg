import test from 'node:test';
import assert from 'node:assert/strict';
import {selectSwimMotion as choose} from '../dev2/ui/swim-motion-selection.mjs';
const run=x=>choose({swimming:true,diving:false,exhausted:false,moving:false,availableClipIds:['swim','swim_tread','dive'],...x});
test('idle tread, moving swim, diving dive',()=>{assert.equal(run({}),'swim_tread');assert.equal(run({moving:true}),'swim');assert.equal(run({diving:true}),'dive')});
test('unavailable clips cannot be simulated',()=>{assert.equal(run({availableClipIds:[]}),null);assert.equal(run({diving:true,availableClipIds:['swim']}),null)});
