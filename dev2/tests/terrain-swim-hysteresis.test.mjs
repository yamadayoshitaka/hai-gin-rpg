import test from 'node:test';
import assert from 'node:assert/strict';
import {shouldEnterSwimming} from '../ui/terrain-swim-transition.mjs';

test('swimming remains active at its floating target',()=>{
 const common={waterY:-5,terrainY:-18,neckHeightM:1.5};
 assert.equal(shouldEnterSwimming({...common,avatarY:-6.6}),true);
 assert.equal(shouldEnterSwimming({...common,avatarY:-6.38,wasSwimming:true}),true);
 assert.equal(shouldEnterSwimming({...common,avatarY:-6.38,wasSwimming:true}),true);
});
test('swimming exits on shallow terrain and above water',()=>{
 assert.equal(shouldEnterSwimming({waterY:-5,terrainY:-6,avatarY:-6.38,neckHeightM:1.5,wasSwimming:true}),false);
 assert.equal(shouldEnterSwimming({waterY:-5,terrainY:-18,avatarY:-4,neckHeightM:1.5,wasSwimming:true}),false);
});
test('cliff fall does not enter swimming before neck immersion',()=>{
 assert.equal(shouldEnterSwimming({waterY:-5,terrainY:-18,avatarY:12,neckHeightM:1.5}),false);
});
