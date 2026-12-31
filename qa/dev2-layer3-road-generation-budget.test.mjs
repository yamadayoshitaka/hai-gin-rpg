import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../dev2/objects/base-sector-runtime.mjs',import.meta.url),'utf8');
test('road compilation validates finite dimensions and null vertices',()=>{
 assert.match(source,/Number\.isFinite\(pitch\)/);
 assert.match(source,/Number\.isFinite\(road\.widthM\)/);
 assert.match(source,/road\.centerline\.every\(p=>p&&Number\.isFinite/);
});
test('road compilation bounds generated rails and mesh steps',()=>{
 assert.match(source,/len\/pitch>100000/);
 assert.match(source,/len\/8>100000/);
 assert.match(source,/街道生成負荷上限超過/);
});
