import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync,existsSync} from 'node:fs';import {planPolylineGuardrails} from './road-guardrail-polyline.mjs';
const html=readFileSync(new URL('../../../dev2/road-natural-diagnostic.html',import.meta.url),'utf8');
test('provisional viewer loads real guardrail GLB and uses curved placement planner',()=>{
 assert.match(html,/planPolylineGuardrails\(/);assert.match(html,/railTemplate\.clone\(true\)/);assert.match(html,/instance\.rotation\.y=p\.headingRad/);
 assert.match(html,/road-guardrail-polyline\.mjs/);
 assert.match(html,/const railAssetId='FIELD_GUARDRAIL_HEWN_MODULAR_V2'/);assert.match(html,/const rail=prefix\+railAssetId\+'\/near\.glb'/);
 assert.ok(existsSync(new URL('../unified/engine/candidates/FIELD_GUARDRAIL_HEWN_MODULAR_V2/near.glb',import.meta.url)));
});
test('provisional curve viewer cannot promote unapproved asset',()=>{
 const r=planPolylineGuardrails({centerline:[{x:0,z:0},{x:0,z:9},{x:9,z:9}],roadWidthM:4.8,guardrail:{sourceAssetId:'FIELD_GUARDRAIL_HEWN_MODULAR_V2',designPitchM:2.4,approved:false}});
 assert.ok(r.placements.length>4);assert.equal(r.productionReady,false);
 assert.ok(r.placements.every(p=>p.status==='provisional_only'));
});

test('2D local road draft is consumed only by provisional 3D diagnostic',()=>{
 assert.match(html,/validateRoadDraft\(JSON\.parse\(raw\)\)/);
 assert.match(html,/silver-reign-dev2-road-draft-v1/);
 assert.match(html,/planPolylineGuardrails\(\{centerline,roadWidthM:road\.widthM/);
 assert.match(html,/正本保存なし/);
});

test('diagnostic uses canonical 256m r26 coordinates and limits GLB count',()=>{assert.match(html,/roadDraftToGuardrailInspectionManifest\(draft,WORLD,registry,railAssetId\)/);assert.match(html,/WORLD\.sectorSize/);assert.match(html,/count\+plan\.placements\.length>2400/);assert.doesNotMatch(html,/metersPerGrid=2\.4/)});

test('3D road preview follows actual shared-vertex terrain height data',()=>{assert.match(html,/createTerrainHeightSampler\(terrain,WORLD\)/);assert.match(html,/erindor-natural-base-placements\.json/);assert.match(html,/terrainHeightAt:\(x,z\)=>sampleHeight\(x\+origin\.x,z\+origin\.z\)/)});

test('guardrail GLB template fits bottom and authored span before curved placement',()=>{assert.match(html,/fitGuardrailTemplate\(await loadAsset\(rail\),THREE\)/);assert.match(html,/railFit\.localSpanAxis/);assert.match(html,/road-glb-fit\.mjs/)});

test('published road viewer uses integrated DEV2 asset URLs',()=>{assert.match(html,/from '\.\/objects\/map-tiles\/road-guardrail-polyline\.mjs'/);assert.match(html,/const prefix='\.\/objects\/unified\/engine\/candidates\/'/);assert.doesNotMatch(html,/\.\.\/dev2-modules\//)});
