import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {planPolylineGuardrails} from '../dev2-modules/objects/map-tiles/road-guardrail-polyline.mjs';

const guardrail={sourceAssetId:'FIELD_GUARDRAIL_HEWN_MODULAR_V2',designPitchM:2.4,approved:false};
const input={centerline:[{x:0,z:0},{x:10,z:0}],roadWidthM:4.8,guardrail};
const registry=JSON.parse(readFileSync(new URL('../dev2/objects/registry.json',import.meta.url),'utf8'));

test('canonical registry permits provisional guardrail inspection but rejects production',()=>{
 const plan=planPolylineGuardrails({...input,registry});
 assert.ok(plan.placements.length>0);
 assert.equal(plan.productionReady,false);
 assert.throws(()=>planPolylineGuardrails({...input,registry,approvedOnly:true}),/unapproved|provisional/);
});
test('registered provisional candidate is allowed only for inspection, not production',()=>{
 const provisional={items:[{id:guardrail.sourceAssetId,placementReady:true,temporaryApproval:true,status:'candidate'}]};
 const plan=planPolylineGuardrails({...input,registry:provisional});
 assert.ok(plan.placements.length>0);
 assert.equal(plan.productionReady,false);
 assert.throws(()=>planPolylineGuardrails({...input,registry:provisional,approvedOnly:true}),/unapproved|provisional/);
});
test('disabled, material-only and malformed registry entries fail closed',()=>{
 for(const item of [{status:'disabled',placementReady:true},{status:'candidate',placementReady:true,materialOnly:true},{status:'candidate',placementReady:false}]){
  assert.throws(()=>planPolylineGuardrails({...input,registry:{items:[{id:guardrail.sourceAssetId,...item}]}}),/not placement-ready/);
 }
 assert.throws(()=>planPolylineGuardrails({...input,registry:{}}),/invalid object registry/);
});
test('3D draft viewer supplies registry to actual polyline instancing',()=>{
 const html=readFileSync(new URL('../dev2/road-natural-diagnostic.html',import.meta.url),'utf8');
 assert.match(html,/registryPromise=fetch\('\.\/objects\/registry\.json'\)/);
 assert.match(html,/terrainHeightAt:\(x,z\)=>sampleHeight\(x\+origin\.x,z\+origin\.z\),registry/);
 assert.match(html,/sourceAssetId:railAssetId/);
});

test('asset-level approved flag cannot override provisional registry status',()=>{
 const fakeApproved={...guardrail,approved:true};
 const plan=planPolylineGuardrails({...input,guardrail:fakeApproved,registry});
 assert.equal(plan.productionReady,false);
 assert.ok(plan.placements.every(x=>x.status==='provisional_only'));
 assert.throws(()=>planPolylineGuardrails({...input,guardrail:fakeApproved,registry,approvedOnly:true}),/provisional|production-ready/);
});
test('formal production requires matching approved object registry record',()=>{
 const formal={items:[{id:guardrail.sourceAssetId,placementReady:true,approved:true,temporaryApproval:false,status:'approved'}]};
 const plan=planPolylineGuardrails({...input,guardrail:{...guardrail,approved:true},registry:formal,approvedOnly:true});
 assert.equal(plan.productionReady,true);
 assert.ok(plan.placements.every(x=>x.status==='approved'));
});
test('extremely long guardrail plans are bounded',()=>{
 assert.throws(()=>planPolylineGuardrails({...input,centerline:[{x:0,z:0},{x:50000,z:0}],registry}),/placement limit exceeded/);
});

test('production mode never bypasses missing registry',()=>{
 assert.throws(()=>planPolylineGuardrails({...input,guardrail:{...guardrail,approved:true},approvedOnly:true}),/requires object registry/);
});
test('long multi-segment centerline preserves ordered placement distances',()=>{
 const centerline=Array.from({length:101},(_,i)=>({x:i*2.4,z:0}));
 const plan=planPolylineGuardrails({...input,centerline,registry});
 assert.ok(plan.placements.length>=198&&plan.placements.length<=200);
 for(let i=2;i<plan.placements.length;i+=2)assert.ok(plan.placements[i].distanceAlongRoadM>plan.placements[i-2].distanceAlongRoadM);
});

test('2D and 3D diagnostics consume one registry-validated guardrail manifest',()=>{
 const viewer=readFileSync(new URL('../dev2/road-natural-diagnostic.html',import.meta.url),'utf8');
 const editor=readFileSync(new URL('../dev2/road-draft-editor.html',import.meta.url),'utf8');
 assert.match(viewer,/roadDraftToGuardrailInspectionManifest\(draft,WORLD,registry,railAssetId\)/);
 assert.match(viewer,/designPitchM:manifest\.designPitchM/);
 assert.match(viewer,/sourceAssetId:manifest\.assetId/);
 assert.match(editor,/roadDraftToGuardrailInspectionManifest\(draft,WORLD,registry\)/);
});

test('3D draft checks provisional registration and placement budget before GLB load',()=>{
 const viewer=readFileSync(new URL('../dev2/road-natural-diagnostic.html',import.meta.url),'utf8');
 const manifest=viewer.indexOf('const manifest=roadDraftToGuardrailInspectionManifest(draft,WORLD,registry,railAssetId)');
 const load=viewer.indexOf('const railFit=fitGuardrailTemplate(await loadAsset(rail),THREE);const template=railFit.template');
 assert.ok(manifest>=0&&load>manifest,'manifest and load order');
});

test('road preview remains inspection-only and cannot bypass formal publication gate',()=>{
 const editor=readFileSync(new URL('../dev2/road-draft-editor.html',import.meta.url),'utf8');
 const viewer=readFileSync(new URL('../dev2/road-natural-diagnostic.html',import.meta.url),'utf8');
 assert.match(editor,/正式な2D正本保存・公開3Dへの反映は行いません/);
 assert.match(viewer,/仮承認検査のみ/);
 assert.match(viewer,/const manifest=roadDraftToGuardrailInspectionManifest/);
 assert.doesNotMatch(editor,/fetch\([^\n]*method:\s*['"]POST/);
});

test('road GLB diagnostic must fail rather than silently render zero registered placements',()=>{
 const viewer=readFileSync(new URL('../dev2/road-natural-diagnostic.html',import.meta.url),'utf8');
 assert.match(viewer,/plan\.placements\.length===0/);
 assert.match(viewer,/配置候補がありません/);
});

test('isolated integration registry retains provisional guardrail and all LOD paths',()=>{
 const source=JSON.parse(readFileSync(new URL('../dev2-modules/objects/registry.json',import.meta.url),'utf8'));
 const target=source.items.filter(x=>x.id==='FIELD_GUARDRAIL_HEWN_MODULAR_V2');
 assert.equal(target.length,1,'isolated source must contain exactly one guardrail');
 const item=target[0];
 assert.equal(item.temporaryApproval,true);
 assert.equal(item.approved,false);
 assert.equal(item.publicationAllowed,false);
 for(const lod of ['near','mid','far']){
  assert.ok(item.lodModels[lod].endsWith('/'+lod+'.glb'));
 }
});

test('isolated guardrail LODs resolve to real binary GLBs, not registry-only references',()=>{
 const source=JSON.parse(readFileSync(new URL('../dev2-modules/objects/registry.json',import.meta.url),'utf8'));
 const item=source.items.find(x=>x.id==='FIELD_GUARDRAIL_HEWN_MODULAR_V2');
 assert.ok(item);
 for(const lod of ['near','mid','far']){
  const path=new URL('../dev2-modules/objects/'+item.lodModels[lod],import.meta.url);
  const data=readFileSync(path);
  assert.ok(data.byteLength>20,lod+' GLB is empty');
  assert.equal(data.toString('ascii',0,4),'glTF',lod+' must be a real GLB');
  assert.equal(data.readUInt32LE(8),data.byteLength,lod+' GLB length mismatch');
 }
});
