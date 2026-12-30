import test from 'node:test';
import assert from 'node:assert/strict';
import {shouldEnterSwimming} from '../dev2/ui/terrain-swim-transition.mjs';
const base={waterY:0,terrainY:-8,neckHeightM:1.6,hasAvatar:true,wasSwimming:false};
test('cliff fall above sea does not teleport to water surface',()=>{
 assert.equal(shouldEnterSwimming({...base,avatarY:12}),false);
 assert.equal(shouldEnterSwimming({...base,avatarY:-1.6}),true);
});
test('shallow seabed prevents swim transition',()=>{
 assert.equal(shouldEnterSwimming({...base,terrainY:-1,avatarY:-1.6}),false);
});
test('swim state remains stable at the floating target',()=>{
 assert.equal(shouldEnterSwimming({...base,avatarY:-1.48,wasSwimming:true}),true);
 assert.equal(shouldEnterSwimming({...base,avatarY:-1.48,wasSwimming:false}),false);
});
test('missing avatar and invalid elevations are rejected',()=>{
 assert.equal(shouldEnterSwimming({...base,avatarY:-1.6,hasAvatar:false}),false);
 assert.throws(()=>shouldEnterSwimming({...base,avatarY:NaN}),/invalid avatar elevation/);
});
