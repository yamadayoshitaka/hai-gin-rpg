import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const html=readFileSync(new URL('../dev2/objects/audio-management.html',import.meta.url),'utf8');
test('curated BGM resolves repo-root data asset from DEV2 UI root',()=>{
 assert.ok(html.includes("new URL('../'+bgm.asset,root)"));
 const root=new URL('https://example.test/hai-gin-rpg/dev2/');
 const asset='data/map-studio/product-bgm/coast.ogg';
 assert.equal(new URL('../'+asset,root).href,'https://example.test/hai-gin-rpg/data/map-studio/product-bgm/coast.ogg');
});
