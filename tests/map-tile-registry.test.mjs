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
const rockAssy=JSON.parse(readFileSync(new URL('../dev2-modules/objects/map-tiles/ASSY_ROCK_001.json',import.meta.url),'utf8'));
const rockCategory=placementCatalog.categories.find(c=>c.id==='nature').children.find(c=>c.id==='rocks');
assert.ok(!rockCategory.items.includes('ASSY_ROCK_001'),'unapproved rock ASSY must stay outside terrain-only item list');
assert.equal(placementCatalog.assemblyReferences.ASSY_ROCK_001.approved,false,'unapproved rock ASSY must remain candidate');
assert.equal(placementCatalog.assemblyReferences.ASSY_ROCK_001.productionPlacement,false,'unapproved rock ASSY must not auto-enter production');
assert.deepEqual(placementCatalog.assemblyReferences.ASSY_ROCK_001.materialOptions,rockAssy.parts[0].parameters.materialOptions);


const mapStudioHtml=readFileSync(new URL('../dev2-modules/objects/map-studio/index.html',import.meta.url),'utf8');
assert.ok(mapStudioHtml.includes('id="assemblyPreview"'),'2D catalog must expose candidate 3D viewer link');
assert.ok(mapStudioHtml.includes('placementCatalog.assemblyReferences?.ASSY_ROCK_001'),'2D catalog must resolve rock ASSY reference');
assert.ok(mapStudioHtml.includes("o.value!=='ASSY_ROCK_001'"),'unapproved ASSY must not be selectable for production placement');

const loadingViewer=readFileSync(new URL('../dev2-modules/objects/map-studio/viewer.html',import.meta.url),'utf8');
const screenMaster=JSON.parse(readFileSync(new URL('../dev2-modules/objects/map-studio/screen-object-master.json',import.meta.url),'utf8'));
const transferSource=readFileSync(new URL('../dev2-modules/objects/map-studio/map-transfer.mjs',import.meta.url),'utf8');
assert.ok(screenMaster.components.some(x=>x.id==='loading-overlay'));
assert.ok(loadingViewer.includes('id="loading-progress"'));
assert.ok(loadingViewer.includes("loadingOverlay.hidden=true"));
assert.ok(transferSource.includes("indexedDB.open(DB,1)"));
assert.ok(mapStudioHtml.includes('await writeTransfer(viewerKey,data)'));
assert.ok(loadingViewer.includes("await readTransfer('dev2-map-viewer-v1')"));
