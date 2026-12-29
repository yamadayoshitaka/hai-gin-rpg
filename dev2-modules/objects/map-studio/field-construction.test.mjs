import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {mapPreviewObjects,buildObjectGraph,isPhotorealisticApproved} from '../object-graph.mjs';
const load=p=>JSON.parse(readFileSync(new URL(p,import.meta.url),'utf8'));
const registry=load('../registry.json'),mainland=load('./erindor-mainland-800.json'),requirements=load('./terrain-material-requirements.json');
const reviewedQuality={photorealistic:true,geometry:true,pbrMaterials:true,seams:true,mobilePerformance:true,evidence:'individual-viewer-review/example'};
test('800 mainland sectors are unique and defined independently of the sea',()=>{
 assert.equal(mainland.sectors.length,800);
 assert.equal(new Set(mainland.sectors.map(s=>s.id)).size,800);
});
test('registered provisional PBR surfaces resolve every available terrain requirement',()=>{
 const byId=new Map(registry.items.map(x=>[x.id,x]));
 for(const requirement of Object.values(requirements.requirements)){
  if(requirement.status==='missing')continue;
  assert.equal(requirement.kind,'pbr_surface');
  const row=byId.get(requirement.plannedAssetId);
  assert(row,requirement.plannedAssetId);
  assert.equal(row.assetType,'pbr_surface');
  assert.equal(row.temporaryApproval,true);
  assert.equal(row.photorealApproved,false);
  for(const key of ['baseColor','normal','roughness'])assert.match(row.pbrMaps?.[key]??'',/\.(png|webp)$/);
 }
});
test('unapproved 3D candidates remain review-only unless explicitly provisionally approved',()=>{
 const graph=buildObjectGraph(registry,{files:[]}),preview=mapPreviewObjects(registry);
 const candidates=registry.items.filter(x=>x.status==='candidate'&&x.assetType!=='pbr_surface');
 assert(candidates.length>0);
 for(const row of candidates){
  if(row.active===false&&row.temporaryApproval!==true)assert.equal(graph.resolve(row.id).ok,false,row.id);
  if(row.active===false&&row.viewerEnabled===true)assert.equal(graph.resolve(row.id,{allowCandidate:true}).ok,true,row.id);
  assert.equal(preview.has(row.id),row.temporaryApproval===true&&Boolean(row.surface?.repoPath||row.candidateModel),row.id);
 }
});
test('PBR-only surfaces are registered as materials, not fake GLB models',()=>{
 const surfaces=registry.items.filter(x=>x.assetType==='pbr_surface');
 assert.equal(surfaces.length,10);
 for(const row of surfaces){
  assert.equal(row.categoryId,'map_tile');
  assert.equal(row.temporaryApproval,true);
  assert.equal(row.photorealApproved,false);
  assert.equal(row.surface?.repoPath,undefined);
  assert.equal(row.activeModel,undefined);
 }
});
test('photoreal quality evidence alone never grants formal approval',()=>{
 const source=registry.items.find(x=>x.categoryId==='map_tile'&&x.status==='candidate'&&x.assetType!=='pbr_surface');
 assert(source);
 const candidate={...source,temporaryApproval:false,approved:false};
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{photorealistic:true}}),false);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{...reviewedQuality,evidence:''}}),false);
 assert.equal(isPhotorealisticApproved({...candidate,qualityReview:{...reviewedQuality,seams:false}}),false);
 assert.equal(mapPreviewObjects({...registry,items:registry.items.map(x=>x.id===candidate.id?{...candidate,qualityReview:reviewedQuality}:x)}).has(candidate.id),false);
});
