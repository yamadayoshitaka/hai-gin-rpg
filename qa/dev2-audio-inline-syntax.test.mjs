import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {spawnSync} from 'node:child_process';
test('audio studio inline module parses as JavaScript and curated regex is valid',()=>{
 const html=readFileSync(new URL('../dev2/objects/audio-management.html',import.meta.url),'utf8');
 const scripts=[...html.matchAll(/<script\\b[^>]*>([\\s\\S]*?)<\\/script>/g)];
 assert.ok(scripts.length>0,'inline script missing');
 for(const [,source] of scripts){
  const result=spawnSync(process.execPath,['--check','--input-type=module'],{input:source,encoding:'utf8'});
  assert.equal(result.status,0,result.stderr);
 }
 assert.match(html,/async function renderCurated\\(\\)/);
});
