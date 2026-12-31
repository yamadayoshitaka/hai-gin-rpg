import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
const root=new URL('../dev2/',import.meta.url);
test('DEV2 menu uses registered base inventory and audio, not old walker',()=>{
 const html=readFileSync(new URL('index.html',root),'utf8');
 for(const path of ['objects/registry.html','objects/audio-management.html']){
  assert.ok(html.includes('href="./'+path+'"'),'missing menu link '+path);
  assert.ok(existsSync(new URL(path,root)),'broken menu link '+path);
 }
 assert.ok(!html.includes('href="./erindor-walk-prototype.html"'));
 assert.ok(!html.includes('href="./world-management.html"'));
});
test('walk viewer retains canonical base and registered road loading',()=>{
 const html=readFileSync(new URL('erindor-walk-prototype.html',root),'utf8');
 assert.match(html,/buildRegisteredRoads\(\)/);
 assert.match(html,/baseLayer3Contact\.register/);
 assert.match(html,/ERD_FOREST_TEXTURE_CLUSTER_V1/);
});
