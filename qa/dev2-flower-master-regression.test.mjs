import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';

// Candidate integrity is conditional on canonical registration. Deleted or never
// registered candidates must not be recreated merely to satisfy an obsolete test.
const registry=JSON.parse(readFileSync(new URL('../dev2/objects/registry.json',import.meta.url),'utf8'));
for(const id of ['FIELD_WILDFLOWER_WHITE_V1','FIELD_WILDFLOWER_YELLOW_V1','FIELD_WILDFLOWER_PURPLE_V1']){
 test(id+' registry and candidate files stay consistent without production approval',()=>{
  const item=registry.items.find(x=>x.id===id);
  const base=new URL('../dev2/objects/generated/'+id+'/',import.meta.url);
  const glb=new URL('candidate.glb',base),metadata=new URL('candidate.json',base);
  if(!item){
   assert.equal(existsSync(glb),false,'unregistered flower GLB must not remain as an orphan');
   assert.equal(existsSync(metadata),false,'unregistered flower metadata must not remain as an orphan');
   return;
  }
  assert.equal(item.approved,false);
  assert.equal(item.active,false);
  assert.ok(existsSync(glb),'registered candidate GLB must exist');
  assert.ok(existsSync(metadata),'registered candidate metadata must exist');
  const bytes=readFileSync(glb);
  assert.ok(bytes.length>=20);
  assert.equal(bytes.toString('ascii',0,4),'glTF');
  assert.equal(bytes.readUInt32LE(4),2);
  assert.equal(bytes.readUInt32LE(8),bytes.length);
  const candidate=JSON.parse(readFileSync(metadata,'utf8'));
  assert.equal(candidate.assetId,id);
 });
}
