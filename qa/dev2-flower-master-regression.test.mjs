import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
const registry=JSON.parse(readFileSync(new URL('../dev2/objects/registry.json',import.meta.url),'utf8'));
for(const id of ['FIELD_WILDFLOWER_WHITE_V1','FIELD_WILDFLOWER_YELLOW_V1','FIELD_WILDFLOWER_PURPLE_V1']){
 test(id+' candidate GLB exists and remains non-production until approved',()=>{
  const item=registry.items.find(x=>x.id===id);
  assert.ok(item,'flower ID must be registered');
  assert.equal(item.approved,false);
  assert.equal(item.active,false);
  const base=new URL('../dev2/objects/generated/'+id+'/',import.meta.url);
  assert.ok(existsSync(new URL('candidate.glb',base)));
  const candidate=JSON.parse(readFileSync(new URL('candidate.json',base),'utf8'));
  assert.equal(candidate.assetId,id);
 });
}
