#!/usr/bin/env node
// Fail-closed DEV2 canonical runtime contract. This intentionally does not mutate any game asset.
import assert from 'node:assert/strict';
import {existsSync,readFileSync} from 'node:fs';
import {resolve,dirname} from 'node:path';
const root=resolve(process.cwd());
const read=(p)=>readFileSync(resolve(root,p),'utf8');
const json=(p)=>JSON.parse(read(p));
const fail=(msg)=>assert.fail('DEV2 SAFETY LOCK: '+msg);
try{
 const contract=json('dev2/contracts/runtime-safety-v1.json');
 assert.equal(contract.schemaVersion,1,'DEV2 safety contract revision must be explicitly reviewed');
 assert.equal(contract.contractId,'SILVER_REIGN_DEV2_NO_ANCESTOR_REVERSION_V1');
 const cfg=contract.invariants,paths=contract.canonicalPaths;
 // These baseline identifiers cannot be silently lowered by editing the contract alone.
 assert.equal(cfg.sectorCount,800);
 assert.equal(cfg.forest.objectId,'ERD_FOREST_TEXTURE_CLUSTER_V1');
 assert.equal(cfg.forest.placements,3010);
 assert.equal(cfg.road.guardrailObjectId,'FIELD_GUARDRAIL_HEWN_MODULAR_V2');
 assert.equal(cfg.road.streamRadiusM,120);
 assert.equal(cfg.road.instanceBudget,96);
 assert.equal(cfg.road.refreshTravelM,8);
 assert.equal(cfg.camera.minDistanceM,8);
 assert.equal(cfg.camera.startDistanceM,11);
 for(const required of ['dev2/erindor-walk-prototype.html','dev2/objects/registry.json','dev2/erindor-natural-base-placements.json','scripts/dev2-regression-lock.mjs']){
  assert.ok(contract.protectedFiles.includes(required),'missing protected-path declaration: '+required);
 }
 for(const p of contract.protectedFiles) assert.ok(existsSync(resolve(root,p)),'protected source missing: '+p);
 const registry=json(paths.objectRegistry);
 const ids=new Map();
 for(const item of registry.items){
  assert.ok(item.id && !ids.has(item.id),'duplicate/empty registered object: '+item.id);
  ids.set(item.id,item);
 }
 const forest=ids.get(cfg.forest.objectId);
 assert.ok(forest,'lightweight forest master was removed');
 assert.equal(forest.renderProfile,cfg.forest.renderProfile);
 assert.equal(forest.placementReady,true);
 assert.equal(forest.temporaryApproval,true);
 assert.equal(forest.approved,false,'do not silently approve provisional forest assets');
 assert.ok(forest.collisionComponents?.some(c=>c.componentId&&c.materialId&&c.shape===cfg.forest.collisionShape),'registered forest layer3 trunk contact is missing');
 const rail=ids.get(cfg.road.guardrailObjectId);
 assert.ok(rail,'guardrail master missing');
 assert.equal(rail.placementReady,true);
 assert.equal(rail.temporaryApproval,true);
 assert.equal(rail.approved,false,'provisional guardrail must not become formally approved');
 assert.equal(rail.publicationAllowed,false,'do not elevate provisional candidate to approved');
 for(const shape of cfg.road.collisionShapes) assert.ok(rail.collisionComponents?.some(c=>c.shape===shape && c.componentId && c.materialId && c.radiusM>0),'guardrail collision identity missing: '+shape);
 const world=json(paths.world);
 assert.equal(world.basePlacements?.length,cfg.sectorCount,'canonical 800-sector world was replaced');
 const sectorIds=new Set(),baseIds=new Set();
 let forestCount=0;
 for(const base of world.basePlacements){
  assert.ok(base.sectorId&&!sectorIds.has(base.sectorId),'missing/duplicate sector identity');
  assert.ok(base.basePlacementId&&!baseIds.has(base.basePlacementId),'missing/duplicate base identity');
  sectorIds.add(base.sectorId);baseIds.add(base.basePlacementId);
  assert.ok(base.layerStack?.some(layer=>layer.layer===3 && layer.source==='surfaceObjectPlacements' && layer.enabled===true),'canonical 3rd layer was disconnected: '+base.sectorId);
  for(const placement of base.surfaceObjectPlacements||[]){
   assert.ok(ids.has(placement.assetId),'unregistered 2D placement forbidden: '+placement.assetId);
   assert.ok(!cfg.forest.disallowedCandidateIds.includes(placement.assetId),'heavy forest replaced lightweight source: '+placement.assetId);
   forestCount+=Number(placement.assetId===cfg.forest.objectId);
  }
 }
 assert.equal(forestCount,cfg.forest.placements,'canonical lightweight forest count regressed');
 const roads=json(paths.roadNetwork);
 assert.equal(roads.coordinateSystem,'WORLD_XZ_METERS');
 assert.equal(roads.roads?.length,cfg.road.count,'canonical road segments disappeared');
 for(const road of roads.roads){
  assert.equal(road.guardrailAssetId,cfg.road.guardrailObjectId,'road references noncanonical rail: '+road.id);
  assert.ok(road.centerline?.length>=2 && road.guardrailPitchM>0,'invalid registered road: '+road.id);
 }
 const action=json(paths.actionRegistry),motion=json(paths.motionRegistry),character=json(paths.characterRegistry);
 const commander=character.characters.find(c=>c.id==='ERD_COMMANDER_FEMALE_001');
 assert.ok(commander,'registered third-person avatar missing');
 for(const id of cfg.water.actionIds){
  const a=action.actions.find(a=>a.id===id),m=motion.motions.find(m=>m.id===id);
  assert.ok(a&&m,'shared water action or motion removed: '+id);
  assert.equal(a.motionId,id);
  assert.equal(a.clipBinding,id);
  assert.equal(a.candidateOnly,true);
  assert.equal(a.temporaryInspectionAllowed,true);
  assert.equal(a.contactVerified,false);
  assert.equal(m.approval,cfg.water.approval);
  assert.ok(commander.requestedActions.includes(id),'water action removed from character: '+id);
 }
 for(const [id,duration] of Object.entries(cfg.battle.comboDurationsSeconds)){
  assert.equal(motion.motions.find(m=>m.id===id)?.duration,duration,'shared bone clip duration missing: '+id);
 }
 const modelPath=resolve(root,dirname(paths.walkViewer),commander.model.published);
 assert.ok(existsSync(modelPath),'registered third-person GLB URL resolves to missing file: '+modelPath);
 const html=read(paths.walkViewer);
 const checks=[
 [/ERD_FOREST_TEXTURE_CLUSTER_V1/,'forest renderer binding'],
 [/const leafColors=|const palette=/,'lightweight textured leaf silhouette'],
 [/new THREE\.CanvasTexture\(foliageCanvas\)/,'registered alpha foliage texture'],
 [/const proceduralFoliageVisuals=new Map\(\)/,'shared one-atlas-per-profile GPU budget'],
 [/roadClearance\.isExcluded\(px,pz\)/,'registered road and guardrail vegetation clearance'],
 [/function buildRegisteredVegetation\(/,'registered layer3 forest renderer'],
 [/baseLayer3Contact\.registerTree/,'base-owned forest contact'],
 [/function refreshGuardrailStream\(force=false\)/,'dynamic moving road rail'],
 [/Math\.hypot\(x-lastGuardrailStreamX,z-lastGuardrailStreamZ\)<8/,'8m stream refresh'],
 [/Math\.hypot\(c\.x-x,c\.z-z\)<120/,'120m stream radius'],
 [/\.slice\(0,96\)/,'96 instance mobile budget'],
 [/guardrailStreamContact=nextContact/,'guardrail material/contact stream replacement'],
 [/guardrailStreamContact\.sweep/,'guardrail collision use in player physics'],
 [/cameraDistance=11/,'third-person camera start distance'],
 [/cameraDistance=Math\.max\(8,cameraDistance\)/,'third-person close camera guard'],
 [/const avatarScale=1\.7\/rawHeight/,'avatar normalized scale']
 ];
 for(const [pattern,label] of checks) if(!pattern.test(html))fail('runtime integration missing: '+label);
 // Missing shared modules used to pass silently when only the renderer compiled.
 for(const p of ['dev2/objects/map-tiles/layer3-canonical-audit.mjs','dev2/objects/map-tiles/common-terrain-base/layer3-face-master-resolver.mjs','dev2/objects/map-tiles/road-master-gate.mjs'])
  assert.ok(existsSync(resolve(root,p)),'canonical dependency missing: '+p);
 console.log('DEV2 SAFETY LOCK PASS: '+cfg.sectorCount+' bases, '+forestCount+' registered lightweight forest placements, '+roads.roads.length+' roads, 3 shared water clips, guarded third-person camera');
}catch(error){
 console.error('::error::DEV2 regression lock rejected integration/release:',error?.message||error);
 process.exitCode=1;
}
