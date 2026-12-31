import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const readJSON=(path)=>JSON.parse(readFileSync(new URL(path,import.meta.url),'utf8'));
const registry=readJSON('../dev2/objects/registry.json');
const bases=readJSON('../dev2/erindor-natural-base-placements.json');
const viewer=readFileSync(new URL('../dev2/erindor-walk-prototype.html',import.meta.url),'utf8');
test('all 800 canonical bases preserve 3010 registered lightweight forest placements',()=>{
 assert.equal(bases.basePlacements.length,800);
 const surface=bases.basePlacements.flatMap(base=>base.surfaceObjectPlacements||[]);
 assert.equal(surface.filter(p=>p.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,3010);
 assert.equal(surface.filter(p=>/NATURE_TREE_VOLUMETRIC_.*_CANDIDATE/.test(p.assetId)).length,0);
 const forest=registry.items.find(item=>item.id==='ERD_FOREST_TEXTURE_CLUSTER_V1');
 assert.ok(forest);
 assert.equal(forest.renderProfile,'crossed_alpha_foliage_instanced_v1');
 assert.equal(forest.temporaryApproval,true);
 assert.equal(forest.approved,false);
 assert.ok(forest.collisionComponents.some(c=>c.componentId&&c.materialId&&c.shape==='registered_trunk_radius'));
 assert.match(viewer,/ERD_FOREST_TEXTURE_CLUSTER_V1/);
 assert.match(viewer,/const leafColors=|const palette=/);
 assert.match(viewer,/new THREE\.CanvasTexture\(foliageCanvas\)/);
 assert.match(viewer,/const proceduralFoliageVisuals=new Map\(\)/);
 assert.match(viewer,/roadClearance\.isExcluded\(px,pz\)/);
});
test('provisional road guardrail retains layer3 contact and moving visibility budget',()=>{
 const rail=registry.items.find(item=>item.id==='FIELD_GUARDRAIL_HEWN_MODULAR_V2');
 assert.ok(rail);
 assert.equal(rail.approved,false);
 assert.equal(rail.publicationAllowed,false);
 for(const shape of ['registered_guardrail_post_radius','registered_guardrail_crossbar_radius']){
  assert.ok(rail.collisionComponents.some(c=>c.shape===shape&&c.radiusM>0&&c.componentId&&c.materialId));
 }
 assert.match(viewer,/function refreshGuardrailStream\(force=false\)/);
 assert.match(viewer,/guardrailStreamContact\.sweep/);
 assert.match(viewer,/cameraDistance=Math\.max\(8,cameraDistance\)/);
});
