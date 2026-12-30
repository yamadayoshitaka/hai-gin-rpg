import test from 'node:test';
import assert from 'node:assert/strict';
import {existsSync,readFileSync} from 'node:fs';
const registry=JSON.parse(readFileSync(new URL('../dev2/objects/registry.json',import.meta.url),'utf8'));
const id='NATURE_REBUILD_ROCK_REVISION';
test('rock candidate has near/mid/far GLB but cannot be treated as registered production object',()=>{
 const base=new URL('../dev2/objects/unified/engine/candidates/'+id+'/',import.meta.url);
 for(const lod of ['near','mid','far'])assert.ok(existsSync(new URL(lod+'.glb',base)),lod);
 const candidate=JSON.parse(readFileSync(new URL('candidate.json',base),'utf8'));
 assert.equal(candidate.recipe.key,'rock');
 const record=registry.items.find(x=>x.id===id);
 assert.ok(!record||record.approved!==true,'candidate must not bypass production approval');
});
