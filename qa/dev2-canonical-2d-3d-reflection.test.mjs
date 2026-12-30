import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const root=new URL('../',import.meta.url);
const page=p=>readFileSync(new URL(p,root),'utf8');
test('2D and 3D viewers expose the same canonical base revision for inspection',()=>{
 const twoD=page('dev2/erindor-2d.html'),threeD=page('dev2/erindor-walk-prototype.html');
 assert.match(twoD,/dataset\.canonicalBaseSha256=hashes\.baseSha256/);
 assert.match(threeD,/dataset\.canonicalBaseSha256=Array\.from\(new Uint8Array\(digest\)/);
 assert.match(twoD,/sha256Text\(rawBase\)/);
 assert.match(threeD,/crypto\.subtle\.digest\('SHA-256',new TextEncoder\(\)\.encode\(canonicalBaseText\)\)/);
 assert.match(twoD,/erindor-natural-base-placements\.json/);
 assert.match(threeD,/erindor-natural-base-placements\.json/);
 assert.match(threeD,/cache:'no-store'/);
});
