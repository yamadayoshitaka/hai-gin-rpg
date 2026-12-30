import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const registry=JSON.parse(readFileSync(new URL('../dev2/objects/registry.json',import.meta.url),'utf8'));
test('registered guardrail near/mid/far are actual valid GLB containers',()=>{
 const rail=registry.items.find(x=>x.id==='FIELD_GUARDRAIL_HEWN_MODULAR_V2');
 assert.ok(rail);assert.equal(rail.approved,false);
 for(const lod of ['near','mid','far']){
  const path=rail.lodModels?.[lod];
  assert.ok(path?.endsWith('.glb'),lod);
  const bytes=readFileSync(new URL('../dev2/objects/'+path,import.meta.url));
  assert.ok(bytes.length>=20,lod);
  assert.equal(bytes.toString('ascii',0,4),'glTF',lod);
  assert.equal(bytes.readUInt32LE(4),2,lod);
  assert.equal(bytes.readUInt32LE(8),bytes.length,lod);
 }
});

test('guardrail crossbar collision does not span gaps wider than actual asset pitch',()=>{
 const source=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
 assert.match(source,/const crossbarLength=Math\\.min\\(c\\.pitch,registryItems\\.find\\(i=>i\\.id===c\\.itemId\\)\\?\\.designPitchM\\|\\|2\\.4\\)/);
 assert.match(source,/const advance=sample\\/samples\\*crossbarLength/);
 assert.match(source,/nextContact\\.register\\(bx,bz,c\\.bar\\.radiusM/);
 assert.match(source,/guardrailStreamContact=nextContact/);
});
