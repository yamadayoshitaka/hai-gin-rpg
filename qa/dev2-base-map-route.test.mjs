import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=p=>JSON.parse(readFileSync(new URL('../'+p,import.meta.url),'utf8'));
const html=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
test('800-sector canonical three-layer base references registered assets',()=>{
 const bases=read('dev2/erindor-natural-base-placements.json').basePlacements;
 const sectors=read('dev2/erindor-800-sectors.json').sectors;
 const ids=new Set(read('dev2/objects/registry.json').items.map(o=>o.id));
 assert.equal(bases.length,800);
 assert.equal(sectors.length,800);
 assert.equal(new Set(bases.map(b=>b.sectorId)).size,800);
 for(const b of bases){
  assert.ok(ids.has(b.baseDefinitionId),b.sectorId+' missing base '+b.baseDefinitionId);
  for(const face of Object.values(b.faces||{}))for(const mat of face.materials||[])assert.ok(ids.has(mat.assetId),b.sectorId+' missing material '+mat.assetId);
  for(const item of b.surfaceObjectPlacements||[])assert.ok(ids.has(item.assetId),b.sectorId+' missing object '+item.assetId);
  assert.deepEqual(b.layerStack.map(x=>x.layer),[1,2,3]);
 }
 assert.deepEqual(new Set(bases.map(b=>b.sectorId)),new Set(sectors.map(s=>s.id)));
});
test('menu opens inventory; old walker not in primary navigation',()=>{
 const menu=html('dev2/index.html'),inventory=html('dev2/objects/registry.html');
 assert.match(menu,/objects\/registry\.html/);
 assert.doesNotMatch(menu,/href="\.\/erindor-walk-prototype\.html"/);
 assert.match(inventory,/base-placement-2d\.html/);
 assert.match(html('dev2/objects/base-placement-2d.html'),/erindor-natural-base-placements\.json/);
 assert.match(html('dev2/objects/base-3d.html'),/erindor-natural-base-placements\.json/);
});
test('audio preview resolves real registered CC0 source paths',()=>{
 const manifest=read('dev2/audio/assets/audio-assets.json');
 const all=Object.values(manifest).filter(v=>v.licenseVerified&&v.commercialUse&&v.category==='effect');
 assert.ok(all.length>0,'CC0 SFX required');
 for(const sound of all){
  assert.match(sound.url,/^assets\/[\w.-]+\.ogg$/);
  assert.doesNotThrow(()=>readFileSync(new URL('../dev2/audio/'+sound.url,import.meta.url)));
 }
});
test('base editor refuses provisional or unapproved placement candidates',()=>{
 const editor=html('dev2/objects/base-placement-2d.html');
 assert.match(editor,/o\.approved===true&&o\.photorealApproved===true/);
 assert.doesNotMatch(editor,/o\.placementReady===true&&o\.temporaryApproval===true/);
 assert.match(editor,/select\.disabled=true/);
 assert.match(editor,/正式合格済み素材なし/);
});

test('2D editor warns before discarding unsaved operations and clears guard after verified save',()=>{
 const editor=html('dev2/objects/base-placement-2d.html');
 assert.match(editor,/addEventListener\('beforeunload',event=>\{/);
 assert.match(editor,/if\(!operations\.length\|\|saving\)return;/);
 assert.match(editor,/event\.preventDefault\(\)/);
 assert.match(editor,/operations\.length=0;refreshDraft\(\);goToRevision\(result\.revision\)/);
});

test('2D save verifies canonical world and 3D index at immutable commit after branch update',()=>{
 const source=readFileSync(new URL('../dev2/objects/base-save-transaction.mjs',import.meta.url),'utf8');
 assert.match(source,/api\('\/contents\/'\+WORLD_PATH\+'\?ref='\+created\.sha\)/);
 assert.match(source,/api\('\/contents\/'\+INDEX_PATH\+'\?ref='\+created\.sha\)/);
 assert.match(source,/savedWorld\.sha!==worldBlob\|\|savedIndex\.sha!==indexBlob/);
 assert.match(source,/finalHead!==created\.sha/);
});

test('layer-3 renderer validates scale, rotation and slope before instance generation',()=>{
 const source=html('dev2/objects/base-sector-runtime.mjs');
 assert.match(source,/Number\.isFinite\(baseScale\)/);
 assert.match(source,/Number\.isFinite\(rotationY\)/);
 assert.match(source,/Number\.isFinite\(slopeLimit\)/);
 assert.match(source,/slopeLimit<0\|\|slopeLimit>90/);
 assert.match(source,/walkableMaxSlopeDeg:slopeLimit/);
});

test('layer-3 renderer rejects partial or non-finite explicit anchor coordinates',()=>{
 const source=html('dev2/objects/base-sector-runtime.mjs');
 assert.match(source,/const hasX=explicitX!=null,hasZ=explicitZ!=null/);
 assert.match(source,/hasX!==hasZ/);
 assert.match(source,/Number\.isFinite\(Number\(explicitX\)\)/);
 assert.match(source,/Number\.isFinite\(Number\(explicitZ\)\)/);
 assert.match(source,/第3層配置アンカー座標不正/);
});
