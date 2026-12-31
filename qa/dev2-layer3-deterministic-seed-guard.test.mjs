import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../dev2/objects/base-sector-runtime.mjs',import.meta.url),'utf8');
test('layer3 rejects nonfinite assembly weight totals before candidate allocation',()=>{
 assert.match(source,/if\(!Number\.isFinite\(sum\)\|\|sum<=0\)throw Error\('ASSY構成重み合計不正'\)/);
});
test('layer3 rejects unsafe placement seeds before integer coercion',()=>{
 assert.match(source,/Number\.isSafeInteger\(rawSeed\)/);
 assert.match(source,/rawSeed<0/);
});
