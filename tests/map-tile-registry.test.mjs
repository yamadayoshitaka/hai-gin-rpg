import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import test from 'node:test';
const root=new URL('../dev2-modules/objects/map-tiles/',import.meta.url);
const load=name=>JSON.parse(readFileSync(new URL(name,root),'utf8'));
test('all terrain materials have unique stable preview IDs and viewer links',()=>{
 const tiles=load('tile-registry.json').tiles;
 const materials=Object.values(load('material-map.json').materials).flat();
 assert.equal(tiles.length,16);
 assert.equal(new Set(tiles.map(x=>x.id)).size,16);
 assert.deepEqual(tiles.map(x=>x.material),materials);
 for(const [i,t] of tiles.entries()){
  assert.equal(t.id,'TERRAIN_MATERIAL_'+String(i+1).padStart(3,'0'));
  assert.equal(t.viewer,'./map-tiles/preview.html?material='+t.material);
  assert.equal(t.approved,false);
 }
});
test('preview action-sound IDs are explicit and unique',()=>{
 const events=load('action-sound-master.json').events;
 assert.equal(events['water.flow'].actionId,'water.flow');
 assert.equal(events['rock.break'].actionId,'rock.break');
 assert.equal(new Set(Object.values(events).map(x=>x.soundId)).size,Object.keys(events).length);
});

import {readFileSync as readWaterFile} from 'node:fs';
const waterAssy=JSON.parse(readWaterFile(new URL('../dev2-modules/objects/map-tiles/ASSY_WATER_FLOW_001.json',import.meta.url)));
if(waterAssy.objectId!=='ASSY_WATER_FLOW_001'||waterAssy.approved!==false||waterAssy.parts.length!==5)throw Error('water ASSY invalid');
if(!waterAssy.interfaces.terrain.geometryIndependent||waterAssy.presets.wideRiver.widthM<=waterAssy.presets.stream.widthM)throw Error('water ASSY terrain independence / width presets invalid');


test('rock assembly preview physics and viewer wiring are consistent',()=>{
 const rock=load('ASSY_ROCK_001.json');
 assert.equal(rock.objectId,'ASSY_ROCK_001');
 assert.equal(rock.approved,false);
 assert.equal(rock.implementationStatus.physics,'preview-only');
 assert.equal(rock.optimization.gpuInstancing,'preview-implemented');
 const physics=rock.physicsPreview;
 assert.ok(physics.fragmentCount>=1&&physics.fragmentCount<=64);
 assert.ok(physics.gravityMps2>0);
 assert.ok(physics.restitution>=0&&physics.restitution<=1);
 assert.ok(physics.horizontalDamping>=0&&physics.horizontalDamping<=1);
 for(const material of rock.parts[0].parameters.materialOptions){
  assert.ok(Number.isFinite(physics.fractureThresholdByMaterial[material]));
  assert.ok(physics.fractureThresholdByMaterial[material]>=physics.impactRange[0]);
  assert.ok(physics.fractureThresholdByMaterial[material]<=physics.impactRange[1]);
 }
 const html=readFileSync(new URL('preview.html',root),'utf8');
 for(const id of ['rockEnabled','rockWidth','rockHeight','rockDepth','rockMaterial','rockImpact','rockRestore','rockImpulse'])
  assert.ok(html.includes('id="'+id+'"'),id);
 assert.ok(html.includes('fragmentBodies.some(b=>!b.settled)'), 'settled fragments must not trigger perpetual GPU matrix uploads');
 assert.ok(html.includes("rockControls.forEach(e=>e.addEventListener('input',scheduleRockUpdate))"), 'rock control rebuilds must be frame-coalesced');
 assert.ok(html.includes('if(rockUpdatePending)return;'), 'rock rebuild must be scheduled only once per frame');
 assert.ok(html.includes('new THREE.InstancedMesh(rockGeometry,mat,12)'), 'rock scatter must reuse primary rock material');
 assert.ok(html.includes('rockFootprintHeight(-2.5,-2,w*.35,d*.35)'), 'primary rock must follow local terrain height with clearance');
 assert.ok(html.includes('rockFootprintHeight(x,z,w*k*.35,d*k*.35)'), 'instanced rocks must follow local terrain height with clearance');
 assert.ok(html.includes('function rockFootprintHeight(x,z,halfW,halfD)'), 'rock footprint sampling must exist');
 assert.ok(html.includes('return center+(top-center)*.7;'), 'footprint placement must balance clearance against hovering');
 assert.ok(html.includes('const rockStrata=Math.sin('), 'rock material must contain layered strata variation');
 assert.ok(html.includes('delta+=rockStrata*23;'), 'rock strata must contribute to procedural albedo');
 assert.ok(html.includes('Math.PI*2*(x*3+y)/128'), 'rock strata must tile periodically across texture boundaries');
 assert.ok(html.includes('new THREE.BufferAttribute(contactColors,4)'), 'contact halo must use vertex RGBA fade');
 assert.ok(html.includes('async function applyRockCandidateTexture(id,revision)'), 'rock preview must support candidate WebP textures');
 assert.ok(html.includes('const candidateTextureRequests=new Map()'), 'candidate WebP requests must be shared');
 assert.ok(html.includes('const rockPositions=rockGeometry.attributes.position'), 'rock geometry must expose low-poly deformation');
 assert.ok(html.includes('rockPositions.setXYZ(i,x*radius,y*radius,z*radius)'), 'rock silhouette must be displaced');
 assert.ok(html.includes('rockGeometry.computeVertexNormals()'), 'rock deformation must update normals');
 assert.ok(html.includes('candidateTextureRequests.has(id)'), 'concurrent candidate loads must deduplicate');
 assert.ok(html.includes('const tex=await loadCandidateTexture(id)'), 'terrain and rock previews must use shared loader');
 assert.ok(html.includes('revision===rockTextureRevision&&rockMesh'), 'rock candidate loading must ignore stale results');
 assert.ok(html.includes('void applyRockCandidateTexture(id,textureRevision)'), 'rock rebuild must request candidate texture');
 assert.ok(html.includes('vertexColors:true,transparent:true'), 'contact halo material must honor vertex alpha');
 assert.ok(html.includes('new THREE.RingGeometry(.55,1.25,32,1)'), 'rock contact halo must use a bounded low-poly ring');
 assert.ok(html.includes('height(px,pz)+.025'), 'rock contact halo must follow terrain height');
 assert.ok(html.includes('rockContact.geometry.dispose()'), 'rock contact halo geometry must be released');
 assert.ok(html.includes('const slopeX=(height(-2.5+.2,-2)-height(-2.5-.2,-2))/.4'), 'main rock must sample terrain slope');
 assert.ok(html.includes('const sx=(height(x+.2,z)-height(x-.2,z))/.4'), 'scatter rocks must sample terrain slope');
 assert.ok(!html.includes('rockInstances.material.dispose()'), 'shared rock material must not be disposed twice');
 for(const binding of ['rockPhysics.fragmentCount','rockPhysics.fractureThresholdByMaterial','rockPhysics.gravityMps2','rockPhysics.restitution','rockPhysics.horizontalDamping','rockPhysics.frameDeltaMaxSeconds','impactControl.min=String(configuredImpactMin)','impactControl.max=String(configuredImpactMax)'])
  assert.ok(html.includes(binding),binding);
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
