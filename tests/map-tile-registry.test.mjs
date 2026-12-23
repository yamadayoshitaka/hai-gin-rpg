import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
const root=new URL('../dev2-modules/objects/map-tiles/',import.meta.url);
const load=name=>JSON.parse(readFileSync(new URL(name,root),'utf8'));
test('registered static map tiles have unique IDs and 2D placement metadata',()=>{
 const tiles=load('tile-registry.json').tiles;
 assert.equal(new Set(tiles.map(x=>x.objectId)).size,tiles.length);
 for(const tile of tiles){
  assert.equal(tile.categoryId,'map_tile');
  assert.equal(tile.approved,false);
  assert.equal(tile.publicationAllowed,false);
  assert.ok(tile.tileId);
  assert.ok(tile.surface?.static);
  assert.ok(tile.name);
 }
});
test('preview action-sound IDs are explicit and unique',()=>{
 const events=load('action-sound-master.json').events;
 assert.equal(events['water.flow'].actionId,'water.flow');
 assert.equal(events['rock.break'].actionId,'rock.break');
 assert.equal(new Set(Object.values(events).map(x=>x.soundId)).size,Object.keys(events).length);
});




const placementCatalog=JSON.parse(readFileSync(new URL('../dev2-modules/objects/map-studio/placement-catalog.json',import.meta.url),'utf8'));
const mapStudioHtml=readFileSync(new URL('../dev2-modules/objects/map-studio/index.html',import.meta.url),'utf8');
assert.equal(load('tile-registry.json').status,'retired','legacy surface tile registry must remain retired');
assert.ok(Array.isArray(load('tile-registry.json').tiles),'retired compatibility registry must remain parseable');
assert.ok(load('tile-registry.json').tiles.every(tile=>tile.approved!==true && tile.publicationAllowed!==true),'retired compatibility entries must never become active');
assert.ok(!placementCatalog.assemblyReferences,'deleted ASSY must not appear in 2D catalog');

const loadingViewer=readFileSync(new URL('../dev2-modules/objects/map-studio/viewer.html',import.meta.url),'utf8');
const screenMaster=JSON.parse(readFileSync(new URL('../dev2-modules/objects/map-studio/screen-object-master.json',import.meta.url),'utf8'));
const transferSource=readFileSync(new URL('../dev2-modules/objects/map-studio/map-transfer.mjs',import.meta.url),'utf8');
assert.ok(screenMaster.components.some(x=>x.id==='loading-overlay'));
assert.ok(loadingViewer.includes('id="loading-progress"'));
assert.ok(loadingViewer.includes("loadingOverlay.hidden=true"));
assert.ok(transferSource.includes("indexedDB.open(DB,1)"));
assert.match(mapStudioHtml,/await\s+writeTransfer\s*\(\s*transferKey\s*,\s*compiled\s*\)/,'2D editor must write compiled map to its area transfer storage');
assert.ok(mapStudioHtml.includes('transferKey=mapTransferKey(layoutName)')&&loadingViewer.includes('await readTransfer(mapTransferKey(layout))'),'area transfer key must be derived by the same function in editor and viewer');
const {mapTransferKey}=await import('../dev2-modules/objects/map-studio/map-transfer.mjs');
assert.equal(mapTransferKey('erindor-layout.json'),'dev2-map-viewer-v2');
assert.notEqual(mapTransferKey('erindor-area-01.json'),mapTransferKey('erindor-area-02.json'));
assert.throws(()=>mapTransferKey('../invalid.json'));
