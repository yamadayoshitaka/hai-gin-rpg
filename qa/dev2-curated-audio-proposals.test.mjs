import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const base=new URL('../',import.meta.url);
test('curated SFX only select licensed registered assets, without modifying active bindings',()=>{
 const proposed=JSON.parse(readFileSync(new URL('dev2/objects/curated-audio-proposals.json',base)));
 const assets=JSON.parse(readFileSync(new URL('dev2/audio/assets/audio-assets.json',base)));
 assert.equal(proposed.status,'proposed_not_activated');
 assert.equal(proposed.policy.noAutomaticOverrides,true);
 for(const group of proposed.effects)for(const id of group.ids){const asset=assets[id];assert.ok(asset,id);assert.equal(asset.category,'effect',id);assert.equal(asset.licenseVerified,true,id);assert.equal(asset.commercialUse,true,id);assert.equal(asset.redistributionAllowed,true,id)}
});
test('curated BGM candidate files are documented in existing CC0 license inventories',()=>{
 const proposed=JSON.parse(readFileSync(new URL('dev2/objects/curated-audio-proposals.json',base)));
 const licenses=readFileSync(new URL('data/map-studio/product-bgm/STAGE_LICENSES.md',base),'utf8')+readFileSync(new URL('data/map-studio/product-bgm/LICENSES.md',base),'utf8');
 for(const bgm of proposed.bgm){assert.match(bgm.asset,/^data\/map-studio\/product-bgm\/[a-z]+\.(ogg|mp3)$/);assert.ok(licenses.includes(bgm.asset.split('/').at(-1)),bgm.asset)}
});
