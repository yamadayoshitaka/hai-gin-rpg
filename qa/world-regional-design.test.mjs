import test from 'node:test';
import assert from 'node:assert/strict';
import {REGIONAL_SITES,regionalConnectivity} from '../src/world-regional-design.mjs';
test('four Celestia sites have large distinct layouts and connected room graphs',()=>{
 assert.equal(REGIONAL_SITES.length,4);
 for(const s of REGIONAL_SITES){
  assert.ok(s.size.every(n=>n>=48));
  assert.ok(regionalConnectivity(s),s.id);
  for(const f of s.floors||[])for(const r of f.rooms){const [x,z,w,d]=r.rect;assert.ok(x>=0&&z>=0&&x+w<=s.size[0]&&z+d<=s.size[1]);}
 }
 assert.equal(REGIONAL_SITES[0].buildings.length,24);
 assert.equal(REGIONAL_SITES[1].floors.length,2);
 assert.equal(REGIONAL_SITES[2].floors.length,3);
 assert.equal(REGIONAL_SITES[3].floors.length,6);
});
