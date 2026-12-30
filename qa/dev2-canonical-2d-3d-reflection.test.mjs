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

test('2D warp carries canonical revision and 3D refuses stale revision',()=>{
 const twoD=page('dev2/erindor-2d.html'),threeD=page('dev2/erindor-walk-prototype.html');
 assert.match(twoD,/searchParams\.set\('expectedBaseSha256',hashes\.baseSha256\)/);
 assert.match(threeD,/new URLSearchParams\(location\.search\)\.get\('expectedBaseSha256'\)/);
 assert.match(threeD,/verifyCanonicalRevision\(expectedBaseSha256,document\.documentElement\.dataset\.canonicalBaseSha256\)/);
 assert.match(threeD,/from '\.\/ui\/canonical-revision-gate\.mjs'/);
});

test('2D and 3D also handshake the canonical object registry revision',()=>{
 const twoD=page('dev2/erindor-2d.html'),threeD=page('dev2/erindor-walk-prototype.html');
 assert.match(twoD,/searchParams\.set\('expectedRegistrySha256',hashes\.registrySha256\)/);
 assert.match(threeD,/registryResponse\.text\(\)/);
 assert.match(threeD,/dataset\.canonicalRegistrySha256=registrySha256/);
 assert.match(threeD,/verifyCanonicalRevision\(new URLSearchParams\(location\.search\)\.get\('expectedRegistrySha256'\),registrySha256\)/);
});

test('2D editor offers validated clipboard request and explicit Actions save link',()=>{
 const twoD=page('dev2/erindor-2d.html');
 assert.match(twoD,/id="edit-copy"/);
 assert.match(twoD,/navigator\.clipboard\.writeText\(JSON\.stringify\(draft\)\)/);
 assert.match(twoD,/applyLayer3Patch\(b,registry,draft,hashes\);await navigator\.clipboard/);
 assert.match(twoD,/actions\/workflows\/dev2-layer3-save\.yml/);
 assert.match(twoD,/el\('edit-copy'\)\.disabled=el\('edit-check'\)\.disabled=el\('edit-git-check'\)\.disabled=el\('edit-reset'\)\.disabled/);
});

test('2D editor confirms published canonical save by comparing expected raw SHA-256',()=>{
 const twoD=page('dev2/erindor-2d.html');
 assert.match(twoD,/id="edit-check"/);
 assert.match(twoD,/const expected=await sha256Text\(JSON\.stringify\(result\.bases,null,2\)\+'\\n'\)/);
 assert.match(twoD,/fetch\('\.\/erindor-natural-base-placements\.json',\{cache:'no-store'\}\)/);
 assert.match(twoD,/if\(actual!==expected\)/);
 assert.match(twoD,/保存済み正本との一致を確認しました/);
});

test('2D distinguishes saved GitHub canonical base from published deployment',()=>{
 const twoD=page('dev2/erindor-2d.html');
 assert.match(twoD,/id="edit-git-check"/);
 assert.match(twoD,/raw\.githubusercontent\.com\/yamadayoshitaka\/hai-gin-rpg\/dev2-objects\/dev2\/erindor-natural-base-placements\.json/);
 assert.match(twoD,/GitHub dev2-objectsの保存正本との一致を確認しました/);
 assert.match(twoD,/公開反映は別途確認してください/);
 assert.match(twoD,/id="edit-check"[^>]*>公開反映を確認/);
});
