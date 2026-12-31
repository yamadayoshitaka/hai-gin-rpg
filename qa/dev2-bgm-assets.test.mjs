import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,statSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
const base=new URL('../dev2/',import.meta.url);
test('all licensed BGM masters resolve to nonempty files within DEV2 audio root',()=>{
 const master=JSON.parse(readFileSync(new URL('objects/bgm-master.json',base),'utf8'));
 assert.equal(master.tracks.length,3);
 for(const track of master.tracks){
  assert.equal(track.licenseVerified,true,track.id);
  assert.equal(track.commercialUse,true,track.id);
  assert.equal(track.redistributionAllowed,true,track.id);
  assert.match(track.src,/^\.\/assets\/audio\/battle\/[\w-]+\.(?:ogg|mp3)$/);
  const file=fileURLToPath(new URL(track.src.replace(/^\.\//,''),base));
  assert.ok(statSync(file).size>1000,track.id+' is missing or empty');
 }
});
