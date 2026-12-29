import test from 'node:test';
import assert from 'node:assert/strict';
import {shouldEnterSwimming} from '../ui/terrain-swim-transition.mjs';
test('cliff fall cannot teleport avatar to water surface',()=>{
 assert.equal(shouldEnterSwimming({waterY:-5,terrainY:-18,avatarY:25,neckHeightM:1.5}),false);
 assert.equal(shouldEnterSwimming({waterY:-5,terrainY:-18,avatarY:-5.5,neckHeightM:1.5}),false);
 assert.equal(shouldEnterSwimming({waterY:-5,terrainY:-18,avatarY:-6.5,neckHeightM:1.5}),true);
});
test('beach and shallow water remain walkable, not swimming',()=>{
 assert.equal(shouldEnterSwimming({waterY:-5,terrainY:-5.4,avatarY:-5.4,neckHeightM:1.5}),false);
 assert.equal(shouldEnterSwimming({waterY:-5,terrainY:-7,avatarY:null,neckHeightM:1.5}),true);
 assert.equal(shouldEnterSwimming({waterY:-5,terrainY:-18,avatarY:-7,neckHeightM:1.5,hasAvatar:false}),false);
});

test('boundary depth must not enter swim when buoyancy target intersects seabed',()=>{
 const waterY=-5,neckHeightM=1.5;
 for(const depth of [1.5,1.6,1.76]){
  assert.equal(shouldEnterSwimming({waterY,terrainY:waterY-depth,avatarY:null,neckHeightM}),false);
 }
 assert.equal(shouldEnterSwimming({waterY,terrainY:-6.78,avatarY:null,neckHeightM}),true);
});
