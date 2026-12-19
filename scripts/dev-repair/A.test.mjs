import {test} from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import {execFileSync} from 'node:child_process';
const file='data/map-studio/objects.json';
test('house entrance clearance and unchanged structural top',()=>{
 const house=JSON.parse(fs.readFileSync(file,'utf8')).objects.find(o=>o.id==='arch-assembly-house');
 const p=id=>house.design.parts.find(x=>x.id===id);
 const floor=p('floor'), lintel=p('lintel'), trim=p('detail-door-top');
 const clear=Math.min(lintel.position[1],trim.position[1])-floor.position[1]-floor.scale[1];
 assert(clear>=2.6-1e-8);
 assert(Math.abs(lintel.position[1]+lintel.scale[1]-3.25)<1e-8);
 assert.equal(lintel.scale[0],2);
});
test('repair is idempotent',()=>{
 const before=fs.readFileSync(file);
 execFileSync(process.execPath,['scripts/dev-repair/A.mjs']);
 assert.deepEqual(fs.readFileSync(file),before);
});
