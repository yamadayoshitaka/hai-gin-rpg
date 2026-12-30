import test from 'node:test';import assert from 'node:assert/strict';import {readFileSync} from 'node:fs';import {validateRoadDraft,addRoadDraft,roadDraftToWorld,roadDraftToCanonicalWorld,roadDraftToGuardrailInspectionManifest} from './road-draft.mjs';
const blank={version:1,roads:[]};const road={id:'road-1',widthM:4.8,centerline:[{x:1,z:2},{x:2,z:3}],approved:false};
test('road draft keeps 800-sector coordinates and world projection',()=>{const d=addRoadDraft(blank,road);assert.equal(d.roads.length,1);assert.deepEqual(roadDraftToWorld(d,100,100)[0].centerline,[{x:100,z:200},{x:200,z:300}]);assert.equal(d.roads[0].centerline[0].x,1)});
test('road draft fails closed on duplicate IDs and formal approval',()=>{const d=addRoadDraft(blank,road);assert.throws(()=>addRoadDraft(d,road),/road ID/);assert.throws(()=>addRoadDraft(blank,{...road,approved:true}),/cannot approve/)});
test('road draft rejects out of bounds and malformed coordinates',()=>{assert.throws(()=>addRoadDraft(blank,{...road,centerline:[{x:0,z:0},{x:41,z:0}]}),/outside/);assert.throws(()=>validateRoadDraft({version:2,roads:[]}),/invalid/);assert.throws(()=>roadDraftToWorld(addRoadDraft(blank,road),0,100),/dimensions/)});

test('r26 canonical 40x20 sectors use 256 meters, not preview scale',()=>{const r=roadDraftToCanonicalWorld(addRoadDraft(blank,road),{columns:40,rows:20,sectorSize:256});assert.deepEqual(r[0].centerline,[{x:256,z:512},{x:512,z:768}]);assert.throws(()=>roadDraftToCanonicalWorld(addRoadDraft(blank,road),{columns:40,rows:20,sectorSize:0}),/canonical/)});

test('registered provisional guardrail produces 2D inspection-only manifest',()=>{
 const registry={items:[{id:'FIELD_GUARDRAIL_HEWN_MODULAR_V2',designPitchM:2.4,temporaryApproval:true,approved:false,placementReady:true,status:'candidate'}]};
 const manifest=roadDraftToGuardrailInspectionManifest(addRoadDraft(blank,road),{columns:40,rows:20,sectorSize:256},registry);
 assert.equal(manifest.canonical,false);assert.equal(manifest.approved,false);
 assert.equal(manifest.roads[0].centerline[0].x,256);
 assert.deepEqual(manifest.roads[0].guardrailEdges,['left','right']);
 assert.throws(()=>roadDraftToGuardrailInspectionManifest(addRoadDraft(blank,road),{columns:40,rows:20,sectorSize:256},{items:[]}),/not registered/);
});

test('2D road editor exports provisional registered guardrail manifest without canonical save',()=>{
 const html=readFileSync(new URL('../road-draft-editor.html',import.meta.url),'utf8');
 assert.match(html,/id="guardrail-export"/);
 assert.match(html,/roadDraftToGuardrailInspectionManifest\(draft,WORLD,registry\)/);
 assert.match(html,/fetch\('\.\/objects\/registry\.json'/);
 assert.match(html,/2D正本への保存・正式承認はしていません/);
});

test('inspection manifest estimates GLB load and rejects excessive placement before rendering',()=>{
 const registry={items:[{id:'FIELD_GUARDRAIL_HEWN_MODULAR_V2',designPitchM:2.4,temporaryApproval:true,approved:false,placementReady:true,status:'candidate'}]};
 const world={columns:40,rows:20,sectorSize:256};
 const one=roadDraftToGuardrailInspectionManifest(addRoadDraft(blank,road),world,registry);
 assert.equal(one.estimatedGuardrailInstances,Math.floor(Math.hypot(256,256)/2.4)*2);
 const long={...road,centerline:[{x:0,z:0},{x:40,z:0}]};
 assert.throws(()=>roadDraftToGuardrailInspectionManifest(addRoadDraft(blank,long),world,registry),/exceeds 2400/);
});

test('empty road draft cannot masquerade as a successful inspection manifest',()=>{
 const registry={items:[{id:'FIELD_GUARDRAIL_HEWN_MODULAR_V2',designPitchM:2.4,temporaryApproval:true,approved:false,placementReady:true,status:'candidate'}]};
 assert.throws(()=>roadDraftToGuardrailInspectionManifest(blank,{columns:40,rows:20,sectorSize:256},registry),/at least one road/);
});

test('inspection rejects invalid IDs and unsafe registered guardrail pitch',()=>{
 const world={columns:40,rows:20,sectorSize:256},draft=addRoadDraft(blank,road);
 const item={id:'FIELD_GUARDRAIL_HEWN_MODULAR_V2',designPitchM:2.4,temporaryApproval:true,approved:false,placementReady:true,status:'candidate'};
 assert.throws(()=>roadDraftToGuardrailInspectionManifest(draft,world,{items:[item]},' '),/invalid guardrail asset ID/);
 assert.throws(()=>roadDraftToGuardrailInspectionManifest(draft,world,{items:[{...item,designPitchM:0.01}]}),/below safe inspection minimum/);
});

test('canonical 800-sector road projection rejects preview-scale sector dimensions',()=>{
 const draft=addRoadDraft(blank,road);
 assert.throws(()=>roadDraftToCanonicalWorld(draft,{columns:40,rows:20,sectorSize:100}),/expected 256m/);
 assert.throws(()=>roadDraftToCanonicalWorld(draft,{columns:40,rows:20,sectorSize:512}),/expected 256m/);
});

test('provisional road inspection rejects duplicate object-master guardrail entries',()=>{
 const world={columns:40,rows:20,sectorSize:256};
 const item={id:'FIELD_GUARDRAIL_HEWN_MODULAR_V2',designPitchM:2.4,temporaryApproval:true,approved:false,placementReady:true,status:'candidate'};
 assert.throws(()=>roadDraftToGuardrailInspectionManifest(addRoadDraft(blank,road),world,{items:[item,{...item}]}),/exactly one registry entry/);
});

test('road validation rejects point arrays and oversized centerlines before projection',()=>{
 assert.throws(()=>addRoadDraft(blank,{...road,centerline:[[1,2],{x:2,z:3}]}),/outside 800-sector grid/);
 assert.throws(()=>addRoadDraft(blank,{...road,centerline:Array.from({length:801},(_,i)=>({x:i/100,z:1}))}),/centerline exceeds limit/);
});

test('road draft rejects excessive winding centerline before any GLB work',()=>{
 const points=Array.from({length:700},(_,i)=>({x:i%2?39:1,z:1+i/100}));
 assert.throws(()=>addRoadDraft(blank,{...road,centerline:points}),/safe world-length limit/);
});
