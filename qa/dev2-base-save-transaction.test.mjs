import assert from 'node:assert/strict';
import {test} from 'node:test';
import {webcrypto} from 'node:crypto';
import {readFileSync} from 'node:fs';
import {WORLD_PATH,REGISTRY_PATH,SECTORS_PATH,ROADS_PATH,INDEX_PATH,BRANCH,REPO,assertCanonical,assertRoadTopology,applyOperations,buildRuntimeIndex,saveBaseTransaction,digestJSON,gitBlobSha,readRevisionJSON} from '../dev2/objects/base-save-transaction.mjs';
if(!globalThis.crypto)Object.defineProperty(globalThis,'crypto',{value:webcrypto});

const approved={approved:true,photorealApproved:true,placementReady:true};
const fixtures=()=>{
 const items=[
 {id:'BASE'}, {id:'ORIGINAL'}, {id:'ERD_FOREST_TEXTURE_CLUSTER_V1'}, {id:'FIELD_GUARDRAIL_HEWN_MODULAR_V2'},
 {id:'PBR',assetType:'pbr_surface',...approved,pbrMaps:{baseColor:'a',normal:'n',roughness:'r'}},
 {id:'GRASS',assetType:'procedural_foliage_cluster',...approved},
 {id:'BAD',assetType:'procedural_rock_cluster',...approved,photorealApproved:false},
 ];
 const bases=Array.from({length:800},(_,i)=>({sectorId:'s'+i,basePlacementId:'b'+i,baseDefinitionId:'BASE',geometry:{gridIndex:[i%40,Math.floor(i/40)],sizeM:[256,256]},faces:{top:{materials:[{assetId:'ORIGINAL',regionUV:[0,0,1,1],materialPlacementId:'m'+i}]}},layerStack:[{layer:1},{layer:2},{layer:3,enabled:true}],surfaceObjectPlacements:[]}));
 for(let i=0;i<3010;i++)bases[i%800].surfaceObjectPlacements.push({placementId:'forest'+i,assetId:'ERD_FOREST_TEXTURE_CLUSTER_V1',countCandidates:120});
 const world={schemaVersion:'terrain-layer-stack-v3',basePlacements:bases},registry={items},sectors={sectors:bases.map(b=>({id:b.sectorId}))},roads={coordinateSystem:'WORLD_XZ_METERS',stages:[{id:'a',sectorId:'s0',x:0,z:0},{id:'b',sectorId:'s1',x:256,z:0}],roads:Array.from({length:105},(_,i)=>({id:'r'+i,fromStageId:'a',toStageId:'b',widthM:4.8,guardrailPitchM:2.4,centerline:[{x:0,z:0},{x:256,z:0}],guardrailAssetId:'FIELD_GUARDRAIL_HEWN_MODULAR_V2'}))};
 const operation={type:'add_layer3_object',sectorId:'s41',basePlacementId:'b41',assetId:'GRASS',placementId:'ERD-EDIT-12345678-1234-1234-1234-123456789abc',localX:9,localZ:11,scale:1.2,rotationY:2};
 return {world,registry,sectors,roads,operation};
};
test('approved operations preserve canonical base and existing forest, round-trip own placements',()=>{
 const {world,registry,sectors,roads,operation}=fixtures();
 assertCanonical(world,registry,sectors,roads);
 const next=applyOperations(world,registry,sectors,roads,[{...operation,type:'set_layer2_surface',assetId:'PBR'},operation]);
 assert.equal(next.basePlacements[41].faces.top.materials[0].assetId,'PBR');
 assert.deepEqual(next.basePlacements[41].geometry,world.basePlacements[41].geometry);
 assert.deepEqual(next.basePlacements[41].surfaceObjectPlacements.slice(0,-1),world.basePlacements[41].surfaceObjectPlacements);
 const p=next.basePlacements[41].surfaceObjectPlacements.at(-1);
 assert.deepEqual([p.x,p.z,p.scale,p.rotationY],[265,267,1.2,2]);
 const changed=applyOperations(next,registry,sectors,roads,[{...operation,type:'update_layer3_object',localX:19}]);
 assert.equal(changed.basePlacements[41].surfaceObjectPlacements.at(-1).x,275);
 const removed=applyOperations(changed,registry,sectors,roads,[{...operation,type:'remove_layer3_object'}]);
 assert.deepEqual(removed.basePlacements.flatMap(b=>b.surfaceObjectPlacements),world.basePlacements.flatMap(b=>b.surfaceObjectPlacements));
 const index=buildRuntimeIndex(next,registry,'a'.repeat(40));
 assert.equal(index.sectors.length,800);
 assert.equal(index.worldBlobSha,'a'.repeat(40));
 assert.equal(index.sectors[41].groups.find(g=>g.assetId==='GRASS').candidateCount,1);
 assert.ok(index.sectors[41].materialIds.includes('PBR'));
});
test('reject unapproved, stale, duplicate, out of bounds, existing assets and corrupt topology',()=>{
 const {world,registry,sectors,roads,operation}=fixtures();
 for(const bad of [{...operation,assetId:'BAD'},{...operation,localZ:-1},{...operation,basePlacementId:'bad'},{...operation,assetId:'ERD_FOREST_TEXTURE_CLUSTER_V1'}, {...operation,type:'remove_layer3_object',placementId:'forest41',assetId:'ERD_FOREST_TEXTURE_CLUSTER_V1'}])assert.throws(()=>applyOperations(world,registry,sectors,roads,[bad]));
 assert.throws(()=>applyOperations(world,registry,sectors,roads,[operation,operation]));
 assert.throws(()=>assertCanonical(world,registry,sectors,{...roads,roads:roads.roads.slice(1)}));
 const corrupted=structuredClone(world);corrupted.basePlacements[0].surfaceObjectPlacements.pop();assert.throws(()=>assertCanonical(corrupted,registry,sectors,roads));
 assert.equal(world.basePlacements.flatMap(b=>b.surfaceObjectPlacements).length,3010);
});
function mockGit(f,{conflict=false,patchError=false,postSaveRace=false,corruptSavedIndex=false}={}){
 const head='a'.repeat(40),tree='b'.repeat(40),created='c'.repeat(40),calls=[];
 const prefix='https://api.github.com/repos/'+REPO;
 const data={[WORLD_PATH]:f.world,[REGISTRY_PATH]:f.registry,[SECTORS_PATH]:f.sectors,[ROADS_PATH]:f.roads};
 let moved=false;
 let refs=0;const blobs=new Map();
 const ok=(value,raw=false)=>({ok:true,status:200,json:async()=>value,text:async()=>raw?JSON.stringify(value):String(value)});
 const mock=async(url,opts)=>{
  assert.ok(url.startsWith(prefix));assert.equal(opts.redirect,'error');assert.equal(opts.headers.Authorization,'Bearer ephemeral');
  const path=url.slice(prefix.length),body=opts.body?JSON.parse(opts.body):null;calls.push({path,method:opts.method,body});
  assert.ok(!JSON.stringify(body).includes('ephemeral'));
  if(path==='/git/ref/heads/'+BRANCH){refs++;return ok({object:{sha:(refs===2&&conflict||refs===3&&postSaveRace)?'d'.repeat(40):moved?created:head}})}
  if(path==='/git/commits/'+head)return ok({tree:{sha:tree}});
  if(path.startsWith('/contents/')){const [p,q]=path.slice(10).split('?');if(q==='ref='+created){assert.ok([WORLD_PATH,INDEX_PATH].includes(p));const entry=[...blobs.entries()].find(([,content])=>{try{const value=JSON.parse(content);return p===WORLD_PATH?value.schemaVersion==='terrain-layer-stack-v3':value.schema==='dev2-base-runtime-index-v1'}catch{return false}});assert.ok(entry,p);return ok({sha:corruptSavedIndex&&p===INDEX_PATH?'f'.repeat(40):entry[0]})}assert.equal(q,'ref='+head);assert.ok(p in data,p);return ok(data[p],true)}
  if(path==='/git/blobs'){const content=Buffer.from(body.content,'base64').toString();const sha=await gitBlobSha(content);blobs.set(sha,content);return ok({sha})}
  if(path==='/git/trees'){assert.equal(body.base_tree,tree);assert.deepEqual(body.tree.map(e=>e.path),[WORLD_PATH,INDEX_PATH]);for(const e of body.tree)assert.ok(blobs.has(e.sha));return ok({sha:'e'.repeat(40)})}
  if(path==='/git/commits'){assert.deepEqual(body.parents,[head]);return ok({sha:created})}
  if(path==='/git/refs/heads/'+BRANCH){assert.deepEqual(body,{sha:created,force:false});if(patchError)return {ok:false,status:422};moved=true;return ok({object:{sha:created}})}
  throw Error('unexpected '+path);
 };
 return {mock,calls,blobs,created};
}
test('atomic saved commit contains canonical world and derived index, fixed branch only',async()=>{
 const f=fixtures(),m=mockGit(f);
 const result=await saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:m.mock});
 assert.equal(result.revision,m.created);
 const world=JSON.parse(m.blobs.get(result.worldBlobSha)),index=JSON.parse(m.blobs.get(result.indexBlobSha));
 assert.equal(index.worldBlobSha,result.worldBlobSha);
 // Reconstruct the exact runtime index that the immutable 3D revision must accept.
 assert.deepEqual(index,buildRuntimeIndex(world,f.registry,await gitBlobSha(JSON.stringify(world,null,2)+'\n')));
 assert.equal(index.sectors.length,800);
 // Exercise the public immutable read path consumed by the 3D viewer after a save.
 const immutableFetch=async(url,opts)=>{
  assert.equal(opts.credentials,'omit');assert.equal(opts.redirect,'error');
  const prefix='https://raw.githubusercontent.com/'+REPO+'/'+result.revision+'/';
  assert.ok(url.startsWith(prefix));
  const path=url.slice(prefix.length);
  const content=path===WORLD_PATH?m.blobs.get(result.worldBlobSha):path===INDEX_PATH?m.blobs.get(result.indexBlobSha):null;
  assert.ok(content,'unexpected immutable path '+path);
  return {ok:true,json:async()=>JSON.parse(content)};
 };
 const immutableWorld=await readRevisionJSON(result.revision,WORLD_PATH,immutableFetch);
 const immutableIndex=await readRevisionJSON(result.revision,INDEX_PATH,immutableFetch);
 assert.deepEqual(immutableWorld,world);
 assert.deepEqual(immutableIndex,buildRuntimeIndex(immutableWorld,f.registry,await gitBlobSha(JSON.stringify(immutableWorld,null,2)+'\n')));
 assert.equal(immutableIndex.worldBlobSha,result.worldBlobSha);
 assert.equal(index.sectors.reduce((n,s)=>n+s.groups.filter(g=>g.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').reduce((sum,g)=>sum+g.placementIds.length,0),0),3010);
 assert.equal(world.basePlacements.length,800);
 assert.equal(m.calls.filter(c=>c.method==='PATCH').length,1);
 assert.deepEqual(m.calls.filter(c=>c.path.includes('?ref='+m.created)).map(c=>c.path.split('?')[0]).sort(),['/contents/'+INDEX_PATH,'/contents/'+WORLD_PATH].sort());
 assert.equal(m.calls.filter(c=>c.path==='/git/ref/heads/'+BRANCH).length,3);
 assert.equal(await gitBlobSha(''), 'e69de29bb2d1d6434b8b29ae775ad8c2e48c5391');
});
test('stale snapshot prevents writes; conflict prevents ref change; ref rejection not success',async()=>{
 const f=fixtures(),args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation]};
 const stale=mockGit(f);await assert.rejects(saveBaseTransaction({...args,expectedWorldDigest:'0'.repeat(64),fetchImpl:stale.mock}),/変更/);
 const sectorStale=mockGit(f);await assert.rejects(saveBaseTransaction({...args,expectedSectorsDigest:'0'.repeat(64),fetchImpl:sectorStale.mock}),/変更/);
 assert.equal(sectorStale.calls.filter(c=>c.method!=='GET').length,0);
 const roadStale=mockGit(f);await assert.rejects(saveBaseTransaction({...args,expectedRoadsDigest:'0'.repeat(64),fetchImpl:roadStale.mock}),/変更/);
 assert.equal(roadStale.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(stale.calls.filter(c=>c.method!=='GET').length,0);
 const collision=mockGit(f,{conflict:true});await assert.rejects(saveBaseTransaction({...args,fetchImpl:collision.mock}),/競合/);
 assert.equal(collision.calls.filter(c=>c.method==='PATCH').length,0);
 const rejected=mockGit(f,{patchError:true});await assert.rejects(saveBaseTransaction({...args,fetchImpl:rejected.mock}),/HTTP 422/);
 const race=mockGit(f,{postSaveRace:true});await assert.rejects(saveBaseTransaction({...args,fetchImpl:race.mock}),/保存後に開発ブランチが更新/);
 assert.equal(race.calls.filter(c=>c.method==='PATCH').length,1);
 assert.equal(race.calls.filter(c=>c.path.includes('?ref='+race.created)).length,2);
 const corrupted=mockGit(f,{corruptSavedIndex:true});await assert.rejects(saveBaseTransaction({...args,fetchImpl:corrupted.mock}),/保存後の正本・3D索引照合失敗/);
 assert.equal(corrupted.calls.filter(c=>c.method==='PATCH').length,1);
 assert.equal(corrupted.calls.filter(c=>c.path.includes('?ref='+corrupted.created)).length,2);
});
test('2D save rejects malformed placement UUID delimiters',()=>{
 const f=fixtures();
 for(const placementId of ['ERD-EDIT-'+ 'a'.repeat(36),'ERD-EDIT-123456781234-1234-1234-123456789abc','ERD-EDIT-12345678-1234-1234-1234-123456789abg']){
  assert.throws(()=>applyOperations(f.world,f.registry,f.sectors,f.roads,[{...f.operation,placementId}]),/新規配置ID不正/);
 }
});

test('canonical save rejects overlapping sector grid cells across 800 sectors',()=>{
 const f=fixtures(),world=structuredClone(f.world);
 world.basePlacements[799].geometry.gridIndex=[...world.basePlacements[41].geometry.gridIndex];
 assert.throws(()=>assertCanonical(world,f.registry,f.sectors,f.roads),/区画グリッド座標重複/);
 assert.throws(()=>applyOperations(world,f.registry,f.sectors,f.roads,[f.operation]),/区画グリッド座標重複/);
});

test('2D save refuses overflowing world coordinates despite finite grid inputs',()=>{
 const f=fixtures();
 const world=structuredClone(f.world);
 world.basePlacements[41].geometry.gridIndex=[Number.MAX_SAFE_INTEGER,0];
 assert.throws(()=>applyOperations(world,f.registry,f.sectors,f.roads,[f.operation]),/区画ベース座標が40×20範囲外/);
 world.basePlacements[41].geometry.gridIndex=[0,Number.MAX_SAFE_INTEGER];
 assert.throws(()=>applyOperations(world,f.registry,f.sectors,f.roads,[f.operation]),/区画ベース座標が40×20範囲外/);
});

test('canonical save rejects malformed geometry in any of 800 sectors',()=>{
 const f=fixtures();
 for(const invalid of [[-1,0],[1.5,0],[0,Number.NaN]]){
  const world=structuredClone(f.world);
  world.basePlacements[799].geometry.gridIndex=invalid;
  assert.throws(()=>assertCanonical(world,f.registry,f.sectors,f.roads),/区画形状不正/);
 }
 for(const invalid of [[0,10],[10,Number.POSITIVE_INFINITY]]){
  const world=structuredClone(f.world);
  world.basePlacements[799].geometry.sizeM=invalid;
  assert.throws(()=>assertCanonical(world,f.registry,f.sectors,f.roads),/区画形状不正/);
 }
});

test('2D save rejects fractional and negative grid coordinates before placement',()=>{
 const f=fixtures();
 for(const invalid of [[1.5,1],[-1,1],[1,-2],[Number.NaN,1],[1,Number.POSITIVE_INFINITY]]){
  const world=structuredClone(f.world);
  world.basePlacements[41].geometry.gridIndex=invalid;
  assert.throws(()=>applyOperations(world,f.registry,f.sectors,f.roads,[f.operation]),/区画形状不正/);
 }
});

test('immutable 3D snapshot lookup accepts only exact SHA and allowlisted canonical files',async()=>{
 await assert.rejects(readRevisionJSON('dev2',WORLD_PATH,()=>{throw Error('should not fetch')}),/不正/);
 const value=await readRevisionJSON('a'.repeat(40),WORLD_PATH,async(url,opts)=>{assert.ok(url.endsWith('/'+'a'.repeat(40)+'/'+WORLD_PATH));assert.equal(opts.credentials,'omit');assert.equal(opts.headers,undefined);return {ok:true,json:async()=>({valid:true})}});
 assert.equal(value.valid,true);
});

test('2D editor carries all four canonical snapshot digests into an isolated save',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-placement-2d.html',import.meta.url),'utf8');
 assert.match(html,/expectedSectorsDigest,expectedRoadsDigest,operations:structuredClone\(operations\)/);
 assert.match(html,/digestJSON\(sectorData\),digestJSON\(roads\)/);
});
test('saved 3D revision rejects missing optimization index while undeployed static preview remains supported',()=>{
 const html=readFileSync(new URL('../dev2/objects/base-3d.html',import.meta.url),'utf8');
 assert.match(html,/else if\(revision\|\|indexResponse.status!==404\)/);
 assert.match(html,/runtimeIndexVerified='not-generated'/);
 assert.match(html,/JSON\.stringify\(runtimeIndex\)!==JSON\.stringify\(expected\)/);
 assert.match(html,/new Set\(runtimeIndex\.sectors\.map\(s=>s\.sectorId\)\)\.size!==800/);
});

test('saved runtime index detects tampered forest placements, materials and world blob SHA',async()=>{
 const f=fixtures(),next=applyOperations(f.world,f.registry,f.sectors,f.roads,[f.operation]);
 const serialized=JSON.stringify(next,null,2)+'\\n';
 const blob=await gitBlobSha(serialized),index=buildRuntimeIndex(next,f.registry,blob);
 const missing=structuredClone(next);missing.basePlacements.pop();
 assert.throws(()=>buildRuntimeIndex(missing,f.registry,blob),/800区画正本不正/);
 const duplicated=structuredClone(next);duplicated.basePlacements[799].sectorId=duplicated.basePlacements[0].sectorId;
 assert.throws(()=>buildRuntimeIndex(duplicated,f.registry,blob),/800区画正本不正/);
 const verify=(candidateWorld,candidateIndex,candidateBlob)=>{
  const expected=buildRuntimeIndex(candidateWorld,f.registry,candidateBlob);
  return JSON.stringify(candidateIndex)===JSON.stringify(expected);
 };
 assert.equal(verify(next,index,blob),true);
 const alteredForest=structuredClone(next);
 alteredForest.basePlacements[0].surfaceObjectPlacements[0].countCandidates++;
 assert.equal(verify(alteredForest,index,blob),false);
 const alteredMaterial=structuredClone(next);
 alteredMaterial.basePlacements[41].faces.top.materials[0].assetId='PBR';
 assert.equal(verify(alteredMaterial,index,blob),false);
 assert.equal(verify(next,index,'f'.repeat(40)),false);
 const extra=structuredClone(index);extra.unregisteredAsset='BAD';
 assert.equal(verify(next,extra,blob),false);
 const alteredIndex=structuredClone(index);alteredIndex.sectors[41].groups[0].candidateCount++;
 assert.equal(verify(next,alteredIndex,blob),false);
});

test('malformed canonical digests are rejected before GitHub network access',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:'bad',expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:m.mock}),/ダイジェスト/);
 assert.equal(m.calls.length,0);
});

test('road topology rejects duplicate IDs, unknown stages and invalid guardrail pitch',()=>{
 const {world,registry,sectors,roads}=fixtures();
 assert.deepEqual(assertRoadTopology(roads,new Set(sectors.sectors.map(s=>s.id))),{stages:2,roads:105});
 const duplicate=structuredClone(roads);duplicate.roads[1].id=duplicate.roads[0].id;
 assert.throws(()=>assertCanonical(world,registry,sectors,duplicate),/道路接続ID/);
 const unknown=structuredClone(roads);unknown.roads[0].toStageId='missing';
 assert.throws(()=>assertCanonical(world,registry,sectors,unknown),/道路接続ID/);
 const pitch=structuredClone(roads);pitch.roads[0].guardrailPitchM=0;
 assert.throws(()=>assertCanonical(world,registry,sectors,pitch),/道路寸法/);
 const endpoint=structuredClone(roads);endpoint.roads[0].centerline[0].x=1;
 assert.throws(()=>assertCanonical(world,registry,sectors,endpoint),/道路端点/);
 const zeroLength=structuredClone(roads);zeroLength.roads[0].centerline.splice(1,0,{x:0,z:0});
 assert.throws(()=>assertCanonical(world,registry,sectors,zeroLength),/長さ0/);
});

test('mixed valid and invalid 2D edits fail atomically before any Git write',async()=>{
 const f=fixtures(),m=mockGit(f);
 const args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),fetchImpl:m.mock};
 const valid={...f.operation};
 const invalid={...f.operation,placementId:'ERD-EDIT-abcdef12-1234-1234-1234-123456789abc',assetId:'BAD'};
 await assert.rejects(saveBaseTransaction({...args,operations:[valid,invalid]}),/正式合格済み/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(m.calls.filter(c=>c.method==='PATCH').length,0);
 assert.equal(f.world.basePlacements[41].surfaceObjectPlacements.some(p=>p.placementId===valid.placementId),false);
});

test('save rejects 501 edits before any Git write',async()=>{
 const f=fixtures(),m=mockGit(f);
 const args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:Array.from({length:501},(_,i)=>({...f.operation,placementId:'ERD-EDIT-'+i.toString(16).padStart(8,'0')+'-1234-1234-1234-123456789abc'})),fetchImpl:m.mock};
 await assert.rejects(saveBaseTransaction(args),/1〜500件/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});

test('malformed canonical JSON aborts 2D save before Git write',async()=>{
 const f=fixtures(),m=mockGit(f),calls=[];
 const broken=async(url,opts)=>{
  calls.push({url,method:opts.method});
  if(url.includes('/contents/'+WORLD_PATH+'?ref='))return {ok:true,status:200,text:async()=>'{invalid JSON'};
  return m.mock(url,opts);
 };
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:broken}),SyntaxError);
 assert.equal(calls.filter(c=>c.method!=='GET').length,0);
});

test('GitHub auth failure stops 2D save without writes or leaked token',async()=>{
 const f=fixtures(),calls=[];
 const mock=async(url,opts)=>{
  calls.push({url,method:opts.method,credentials:opts.credentials,redirect:opts.redirect});
  return {ok:false,status:401};
 };
 const args={token:'ephemeral-secret',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock};
 await assert.rejects(saveBaseTransaction(args),err=>err.message.includes('HTTP 401')&&!err.message.includes('ephemeral-secret'));
 assert.equal(calls.length,1);
 assert.equal(calls[0].method,'GET');
 assert.equal(calls[0].credentials,'omit');
 assert.equal(calls[0].redirect,'error');
});

test('GitHub throttling stops 2D save without any write',async()=>{
 const f=fixtures();
 for(const status of [403,429,503]){
  const calls=[];
  const mock=async(url,opts)=>{calls.push({url,method:opts.method});return {ok:false,status};};
  const args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock};
  await assert.rejects(saveBaseTransaction(args),new RegExp('HTTP '+status));
  assert.equal(calls.length,1);
  assert.equal(calls[0].method,'GET');
 }
});

test('Git blob SHA mismatch aborts before tree, commit and branch update',async()=>{
 const f=fixtures(),m=mockGit(f),calls=[];
 const mock=async(url,opts)=>{
  const path=url.slice(('https://api.github.com/repos/'+REPO).length);
  calls.push({path,method:opts.method});
  if(path==='/git/blobs')return {ok:true,status:200,json:async()=>({sha:'0'.repeat(40)})};
  return m.mock(url,opts);
 };
 const args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock};
 await assert.rejects(saveBaseTransaction(args),/Git blob SHA不一致/);
 assert.equal(calls.filter(c=>c.path==='/git/trees'||c.path==='/git/commits'||c.method==='PATCH').length,0);
});

test('Git tree SHA corruption aborts before commit and ref mutation',async()=>{
 const f=fixtures(),m=mockGit(f),calls=[];
 const mock=async(url,opts)=>{
  const path=url.slice(('https://api.github.com/repos/'+REPO).length);
  calls.push({path,method:opts.method});
  if(path==='/git/trees')return {ok:true,status:200,json:async()=>({sha:'invalid-tree-sha'})};
  return m.mock(url,opts);
 };
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock}),/Git tree SHA不正/);
 assert.equal(calls.filter(c=>c.path==='/git/commits'||c.method==='PATCH').length,0);
 assert.equal(calls.filter(c=>c.path==='/git/trees').length,1);
});

test('invalid commit SHA aborts without mutating isolated branch',async()=>{
 const f=fixtures(),m=mockGit(f),calls=[];
 const mock=async(url,opts)=>{
  const path=url.slice(('https://api.github.com/repos/'+REPO).length);
  calls.push({path,method:opts.method});
  if(path==='/git/commits'&&opts.method==='POST')return {ok:true,status:200,json:async()=>({sha:'not-a-git-sha'})};
  return m.mock(url,opts);
 };
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock}),/Git commit SHA不正/);
 assert.equal(calls.filter(c=>c.method==='PATCH').length,0);
 assert.equal(calls.filter(c=>c.path==='/git/commits'&&c.method==='POST').length,1);
});

test('post-commit branch update refuses mismatched ref response',async()=>{
 const f=fixtures(),m=mockGit(f),calls=[];
 const mock=async(url,opts)=>{
  const path=url.slice(('https://api.github.com/repos/'+REPO).length);
  calls.push({path,method:opts.method});
  if(opts.method==='PATCH')return {ok:true,status:200,json:async()=>({object:{sha:'0'.repeat(40)}})};
  return m.mock(url,opts);
 };
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock}),/保存コミット照合失敗/);
 assert.equal(calls.filter(c=>c.method==='PATCH').length,1);
 assert.equal(calls.filter(c=>c.path.includes('/contents/')&&c.path.includes('?ref=')&&c.method==='GET').length,4);
});

test('GitHub ref update conflict HTTP 409 never reports saved revision',async()=>{
 const f=fixtures(),m=mockGit(f),calls=[];
 const mock=async(url,opts)=>{
  const path=url.slice(('https://api.github.com/repos/'+REPO).length);
  calls.push({path,method:opts.method});
  if(opts.method==='PATCH')return {ok:false,status:409};
  return m.mock(url,opts);
 };
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock}),/HTTP 409.*競合/);
 assert.equal(calls.filter(c=>c.method==='PATCH').length,1);
 assert.equal(calls.filter(c=>c.path.includes('?ref='+m.created)).length,0);
});

test('saved canonical readback SHA mismatch fails instead of reporting success',async()=>{
 const f=fixtures(),m=mockGit(f,{corruptSavedIndex:true});
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:m.mock}),/保存後の正本・3D索引照合失敗/);
 assert.equal(m.calls.filter(c=>c.method==='PATCH').length,1);
 assert.equal(m.calls.filter(c=>c.path.includes('?ref='+m.created)).length,2);
});

test('saved canonical world readback SHA mismatch fails instead of reporting success',async()=>{
 const f=fixtures(),m=mockGit(f),calls=[];
 const mock=async(url,opts)=>{
  const path=url.slice(('https://api.github.com/repos/'+REPO).length);
  calls.push({path,method:opts.method});
  if(path==='/contents/'+WORLD_PATH+'?ref='+m.created)return {ok:true,status:200,json:async()=>({sha:'f'.repeat(40)})};
  return m.mock(url,opts);
 };
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock}),/保存後の正本・3D索引照合失敗/);
 assert.equal(calls.filter(c=>c.method==='PATCH').length,1);
 assert.equal(calls.filter(c=>c.path.includes('?ref='+m.created)).length,2);
});

test('saved readback HTTP failure does not report success after ref update',async()=>{
 const f=fixtures(),m=mockGit(f),calls=[];
 const mock=async(url,opts)=>{
  const path=url.slice(('https://api.github.com/repos/'+REPO).length);
  calls.push({path,method:opts.method});
  if(path==='/contents/'+INDEX_PATH+'?ref='+m.created)return {ok:false,status:503};
  return m.mock(url,opts);
 };
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock}),/HTTP 503/);
 assert.equal(calls.filter(c=>c.method==='PATCH').length,1);
 assert.equal(calls.filter(c=>c.path.includes('?ref='+m.created)).length,2);
});

test('post-save branch race is not reported as a successful save',async()=>{
 const f=fixtures(),m=mockGit(f,{postSaveRace:true});
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:m.mock}),/保存後に開発ブランチが更新/);
 assert.equal(m.calls.filter(c=>c.method==='PATCH').length,1);
 assert.equal(m.calls.filter(c=>c.path==='/git/ref/heads/'+BRANCH).length,3);
 assert.equal(m.calls.filter(c=>c.path.includes('?ref='+m.created)).length,2);
});

test('pre-commit branch race refuses ref PATCH despite prepared blobs and tree',async()=>{
 const f=fixtures(),m=mockGit(f,{conflict:true});
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:m.mock}),/ブランチ更新競合/);
 assert.equal(m.calls.filter(c=>c.path==='/git/ref/heads/'+BRANCH).length,2);
 assert.equal(m.calls.filter(c=>c.method==='PATCH').length,0);
 assert.equal(m.calls.filter(c=>c.path==='/git/commits'&&c.method==='POST').length,1);
});

test('unavailable final HEAD verification never returns successful save',async()=>{
 const f=fixtures(),m=mockGit(f),calls=[];
 const mock=async(url,opts)=>{
  const path=url.slice(('https://api.github.com/repos/'+REPO).length);
  calls.push({path,method:opts.method});
  if(path==='/git/ref/heads/'+BRANCH&&calls.filter(c=>c.path===path).length===3)return {ok:false,status:503};
  return m.mock(url,opts);
 };
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation],fetchImpl:mock}),/HTTP 503/);
 assert.equal(calls.filter(c=>c.method==='PATCH').length,1);
 assert.equal(calls.filter(c=>c.path==='/git/ref/heads/'+BRANCH).length,3);
});

test('immutable 3D revision reader rejects invalid revision and unregistered paths before network',async()=>{
 let requests=0;const forbidden=async()=>{requests++;throw Error('unexpected network');};
 for(const revision of ['', '../main', 'A'.repeat(40), 'a'.repeat(39), 'a'.repeat(41), 'a'.repeat(40)+'?ref=main']){
  await assert.rejects(readRevisionJSON(revision,WORLD_PATH,forbidden),/不正な参照/);
 }
 for(const path of ['../secrets','dev2/objects/../../README.md','dev2/objects/unregistered.glb','https://example.com/a',WORLD_PATH+'?raw=true']){
  await assert.rejects(readRevisionJSON('a'.repeat(40),path,forbidden),/不正な参照/);
 }
 assert.equal(requests,0);
});

test('immutable 3D revision fetch failure cannot fall back to mutable branch',async()=>{
 const revision='a'.repeat(40),seen=[];
 const fetchImpl=async(url,opts)=>{
  seen.push({url,opts});
  return {ok:false,status:404};
 };
 await assert.rejects(readRevisionJSON(revision,INDEX_PATH,fetchImpl),/HTTP 404/);
 assert.equal(seen.length,1);
 assert.equal(seen[0].url,'https://raw.githubusercontent.com/'+REPO+'/'+revision+'/'+INDEX_PATH);
 assert.equal(seen[0].opts.credentials,'omit');
 assert.equal(seen[0].opts.redirect,'error');
 assert.equal(seen[0].opts.cache,'no-store');
});

test('immutable 3D revision JSON parser rejects malformed body without retry',async()=>{
 const revision='a'.repeat(40),seen=[];
 const fetchImpl=async(url,opts)=>{
  seen.push(url);
  return {ok:true,status:200,json:async()=>{throw new SyntaxError('invalid JSON')}};
 };
 await assert.rejects(readRevisionJSON(revision,WORLD_PATH,fetchImpl),SyntaxError);
 assert.deepEqual(seen,['https://raw.githubusercontent.com/'+REPO+'/'+revision+'/'+WORLD_PATH]);
});

test('multi-operation save is all-or-nothing when a later placement is invalid',async()=>{
 const f=fixtures(),m=mockGit(f);
 const initial=structuredClone(f.world);
 const args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},f.operation,{...f.operation,placementId:'ERD-EDIT-aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa',localX:-1}],fetchImpl:m.mock};
 await assert.rejects(saveBaseTransaction(args),/配置座標/);
 assert.deepEqual(f.world,initial);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(m.blobs.size,0);
});

test('batch rejects duplicate placement IDs across different sectors without Git writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 const other={...f.operation,sectorId:'s42',basePlacementId:'b42'};
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,other],fetchImpl:m.mock}),/重複/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].surfaceObjectPlacements.some(p=>p.placementId===f.operation.placementId),false);
 assert.equal(f.world.basePlacements[42].surfaceObjectPlacements.some(p=>p.placementId===f.operation.placementId),false);
});

test('500 valid placements in one batch preserve existing 3010 forest placements and build 3D index',()=>{
 const f=fixtures(),ops=Array.from({length:500},(_,i)=>({...f.operation,placementId:'ERD-EDIT-'+i.toString(16).padStart(8,'0')+'-1234-1234-1234-123456789abc',localX:1+i%250,localZ:2+Math.floor(i/250)}));
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,ops);
 const sector=next.basePlacements[41];
 assert.equal(sector.surfaceObjectPlacements.length,f.world.basePlacements[41].surfaceObjectPlacements.length+500);
 assert.equal(new Set(sector.surfaceObjectPlacements.map(p=>p.placementId)).size,sector.surfaceObjectPlacements.length);
 assert.equal(next.basePlacements.reduce((n,b)=>n+b.surfaceObjectPlacements.filter(p=>p.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,0),3010);
 assert.equal(buildRuntimeIndex(next,f.registry,'a'.repeat(40)).sectors[41].groups.find(g=>g.assetId==='GRASS').candidateCount,500);
 assert.equal(f.world.basePlacements[41].surfaceObjectPlacements.length,sector.surfaceObjectPlacements.length-500);
});

test('maximum 500-operation transaction persists derived index and exact forest count',async()=>{
 const f=fixtures(),m=mockGit(f);
 const operations=Array.from({length:500},(_,i)=>({...f.operation,placementId:'ERD-EDIT-'+i.toString(16).padStart(8,'0')+'-5678-5678-5678-123456789abc',localX:1+i%250,localZ:2+Math.floor(i/250)}));
 const result=await saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations,fetchImpl:m.mock});
 const saved=JSON.parse(m.blobs.get(result.worldBlobSha)),index=JSON.parse(m.blobs.get(result.indexBlobSha));
 assert.equal(result.revision,m.created);
 assert.equal(saved.basePlacements[41].surfaceObjectPlacements.filter(p=>p.assetId==='GRASS').length,500);
 assert.equal(index.sectors[41].groups.find(g=>g.assetId==='GRASS').candidateCount,500);
 assert.equal(saved.basePlacements.reduce((n,b)=>n+b.surfaceObjectPlacements.filter(p=>p.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,0),3010);
 assert.equal(m.calls.filter(c=>c.method==='PATCH').length,1);
});

test('500 operations distributed over 800 sectors preserve per-sector 3D index and forest',()=>{
 const f=fixtures();
 const operations=Array.from({length:500},(_,i)=>({...f.operation,sectorId:'s'+i,basePlacementId:'b'+i,placementId:'ERD-EDIT-'+i.toString(16).padStart(8,'0')+'-abcd-abcd-abcd-123456789abc',localX:4,localZ:5}));
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,operations);
 const index=buildRuntimeIndex(next,f.registry,'a'.repeat(40));
 assert.equal(index.sectors.length,800);
 for(let i=0;i<800;i++){
  const group=index.sectors[i].groups.find(g=>g.assetId==='GRASS');
  assert.equal(group?.candidateCount??0,i<500?1:0);
  assert.equal(next.basePlacements[i].surfaceObjectPlacements.filter(p=>p.assetId==='GRASS').length,i<500?1:0);
 }
 assert.equal(next.basePlacements.reduce((n,b)=>n+b.surfaceObjectPlacements.filter(p=>p.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,0),3010);
 assert.equal(f.world.basePlacements.reduce((n,b)=>n+b.surfaceObjectPlacements.filter(p=>p.assetId==='GRASS').length,0),0);
});

test('500 cross-sector operations commit one canonical world and one 3D index',async()=>{
 const f=fixtures(),m=mockGit(f);
 const operations=Array.from({length:500},(_,i)=>({...f.operation,sectorId:'s'+i,basePlacementId:'b'+i,placementId:'ERD-EDIT-'+i.toString(16).padStart(8,'0')+'-dddd-dddd-dddd-123456789abc',localX:4,localZ:5}));
 const result=await saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations,fetchImpl:m.mock});
 const world=JSON.parse(m.blobs.get(result.worldBlobSha)),index=JSON.parse(m.blobs.get(result.indexBlobSha));
 assert.equal(world.basePlacements.length,800);
 assert.equal(index.sectors.length,800);
 for(let i=0;i<800;i++){
  assert.equal(world.basePlacements[i].surfaceObjectPlacements.filter(p=>p.assetId==='GRASS').length,i<500?1:0);
  assert.equal(index.sectors[i].groups.find(g=>g.assetId==='GRASS')?.candidateCount??0,i<500?1:0);
 }
 assert.equal(world.basePlacements.reduce((n,b)=>n+b.surfaceObjectPlacements.filter(p=>p.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,0),3010);
 assert.equal(m.calls.filter(c=>c.method==='PATCH').length,1);
});

test('mixed layer2 and layer3 edits round-trip through a single immutable Git commit',async()=>{
 const f=fixtures(),m=mockGit(f);
 const ops=[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},f.operation,{...f.operation,type:'update_layer3_object',localX:19,localZ:21,rotationY:1}];
 const result=await saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:ops,fetchImpl:m.mock});
 const world=JSON.parse(m.blobs.get(result.worldBlobSha)),index=JSON.parse(m.blobs.get(result.indexBlobSha));
 assert.equal(world.basePlacements[41].faces.top.materials[0].assetId,'PBR');
 const p=world.basePlacements[41].surfaceObjectPlacements.find(p=>p.placementId===f.operation.placementId);
 assert.deepEqual([p.x,p.z,p.rotationY],[275,277,1]);
 assert.ok(index.sectors[41].materialIds.includes('PBR'));
 assert.equal(index.sectors[41].groups.find(g=>g.assetId==='GRASS').candidateCount,1);
 assert.equal(m.calls.filter(c=>c.method==='PATCH').length,1);
});

test('batch rejects an unapproved layer2 surface after a valid layer3 edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'set_layer2_surface',assetId:'BAD'}],fetchImpl:m.mock}),/PBR素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].surfaceObjectPlacements.some(p=>p.placementId===f.operation.placementId),false);
});
test('batch rejects removal of protected forest after a valid PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,type:'remove_layer3_object',placementId:'forest41',assetId:'ERD_FOREST_TEXTURE_CLUSTER_V1'}],fetchImpl:m.mock}),/既存保護配置/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('batch rejects second duplicate placement after PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},f.operation,f.operation],fetchImpl:m.mock}),/重複/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});

test('mixed batch rejects invalid sector after valid PBR edit with zero Git writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,sectorId:'missing'}],fetchImpl:m.mock}),/区画またはベースID/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('mixed batch rejects out-of-bounds local coordinate after valid PBR edit',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,localX:256}],fetchImpl:m.mock}),/配置座標・倍率・角度/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('mixed batch rejects unsupported edit after valid layer3 addition without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'replace_world'}],fetchImpl:m.mock}),/未対応の編集操作/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].surfaceObjectPlacements.some(p=>p.placementId===f.operation.placementId),false);
});
test('mixed batch rejects malformed new placement ID after valid PBR edit',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,placementId:'../unsafe'}],fetchImpl:m.mock}),/新規配置ID不正/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});

test('mixed batch rejects NaN scale after a valid PBR edit with no Git writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,scale:NaN}],fetchImpl:m.mock}),/配置座標・倍率・角度/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('mixed batch rejects negative rotation after valid PBR edit with no Git writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,rotationY:-0.01}],fetchImpl:m.mock}),/配置座標・倍率・角度/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});
test('mixed batch rejects over-limit scale after valid PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,scale:10.01}],fetchImpl:m.mock}),/配置座標・倍率・角度/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('mixed batch rejects a layer3 asset lacking photoreal approval after PBR edit',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,assetId:'BAD'}],fetchImpl:m.mock}),/正式合格済み第3層素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});

test('mixed batch rejects infinite local X after PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,localX:Infinity}],fetchImpl:m.mock}),/配置座標・倍率・角度/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('mixed batch rejects local Z below margin after PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,localZ:0}],fetchImpl:m.mock}),/配置座標・倍率・角度/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('mixed batch rejects rotation greater than full turn after PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,rotationY:Math.PI*2+0.01}],fetchImpl:m.mock}),/配置座標・倍率・角度/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('mixed batch rejects scale below minimum after PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,scale:0.09}],fetchImpl:m.mock}),/配置座標・倍率・角度/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});

test('mixed batch rejects unregistered layer3 asset after PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,assetId:'NOT_IN_MASTER'}],fetchImpl:m.mock}),/正式合格済み第3層素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('mixed batch rejects unregistered PBR asset after valid layer3 edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'set_layer2_surface',assetId:'NOT_IN_MASTER'}],fetchImpl:m.mock}),/正式合格済みPBR素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].surfaceObjectPlacements.some(p=>p.placementId===f.operation.placementId),false);
});
test('mixed batch rejects update of missing placement after PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,type:'update_layer3_object'}],fetchImpl:m.mock}),/既存保護配置/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('mixed batch rejects removal of missing placement after PBR edit without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,type:'remove_layer3_object'}],fetchImpl:m.mock}),/既存保護配置/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});

test('layer3 add then update within one transaction persists final coordinates',()=>{
 const f=fixtures();
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,[f.operation,{...f.operation,type:'update_layer3_object',localX:20,localZ:22,rotationY:1.5}]);
 const p=next.basePlacements[41].surfaceObjectPlacements.find(p=>p.placementId===f.operation.placementId);
 assert.deepEqual([p.x,p.z,p.rotationY],[276,278,1.5]);
 assert.equal(next.basePlacements[41].surfaceObjectPlacements.filter(p=>p.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,f.world.basePlacements[41].surfaceObjectPlacements.length);
});
test('layer3 add then remove within one transaction is a no-op and save refuses Git writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'remove_layer3_object'}],fetchImpl:m.mock}),/変更なし/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});
test('layer3 add then remove then re-add same placement ID is rejected without writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'remove_layer3_object'},f.operation],fetchImpl:m.mock}),/新規配置ID不正または重複/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});
test('independent layer3 additions to two sectors preserve sector-specific world coordinates',()=>{
 const f=fixtures();
 const second={...f.operation,sectorId:'s42',basePlacementId:'b42',placementId:'ERD-EDIT-87654321-1234-1234-1234-123456789abc'};
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,[f.operation,second]);
 assert.equal(next.basePlacements[41].surfaceObjectPlacements.find(p=>p.placementId===f.operation.placementId).x,265);
 assert.equal(next.basePlacements[42].surfaceObjectPlacements.find(p=>p.placementId===second.placementId).x,521);
 const idx=buildRuntimeIndex(next,f.registry,'a'.repeat(40));
 assert.equal(idx.sectors[41].groups.find(g=>g.assetId==='GRASS').candidateCount,1);
 assert.equal(idx.sectors[42].groups.find(g=>g.assetId==='GRASS').candidateCount,1);
});

test('PBR surface edit followed by identical PBR edit remains one canonical material',()=>{
 const f=fixtures(),op={...f.operation,type:'set_layer2_surface',assetId:'PBR'};
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,[op,op]);
 assert.equal(next.basePlacements[41].faces.top.materials.length,1);
 assert.equal(next.basePlacements[41].faces.top.materials[0].assetId,'PBR');
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('PBR surface edit followed by another sector edit leaves other sectors unchanged',()=>{
 const f=fixtures(),op={...f.operation,type:'set_layer2_surface',assetId:'PBR'};
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,[op,{...op,sectorId:'s42',basePlacementId:'b42'}]);
 assert.equal(next.basePlacements[41].faces.top.materials[0].assetId,'PBR');
 assert.equal(next.basePlacements[42].faces.top.materials[0].assetId,'PBR');
 assert.equal(next.basePlacements[43].faces.top.materials[0].assetId,'ORIGINAL');
 assert.equal(next.basePlacements.reduce((n,b)=>n+b.surfaceObjectPlacements.filter(p=>p.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,0),3010);
});
test('layer3 add and update to same coordinates preserves a single placement',()=>{
 const f=fixtures();
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,[f.operation,{...f.operation,type:'update_layer3_object'}]);
 assert.equal(next.basePlacements[41].surfaceObjectPlacements.filter(p=>p.placementId===f.operation.placementId).length,1);
 assert.equal(next.basePlacements[41].surfaceObjectPlacements.find(p=>p.placementId===f.operation.placementId).x,265);
});
test('PBR edit followed by layer3 add then remove persists only the PBR edit',()=>{
 const f=fixtures(),op={...f.operation,type:'set_layer2_surface',assetId:'PBR'};
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,[op,f.operation,{...f.operation,type:'remove_layer3_object'}]);
 assert.equal(next.basePlacements[41].faces.top.materials[0].assetId,'PBR');
 assert.equal(next.basePlacements[41].surfaceObjectPlacements.some(p=>p.placementId===f.operation.placementId),false);
 const idx=buildRuntimeIndex(next,f.registry,'a'.repeat(40));
 assert.ok(idx.sectors[41].materialIds.includes('PBR'));
 assert.equal(idx.sectors[41].groups.some(g=>g.assetId==='GRASS'),false);
});

test('500 repeated PBR edits to one sector collapse to one material and retain forests',()=>{
 const f=fixtures(),op={...f.operation,type:'set_layer2_surface',assetId:'PBR'};
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,Array.from({length:500},()=>({...op})));
 assert.equal(next.basePlacements[41].faces.top.materials.length,1);
 assert.equal(next.basePlacements[41].faces.top.materials[0].assetId,'PBR');
 assert.equal(next.basePlacements.reduce((n,b)=>n+b.surfaceObjectPlacements.filter(p=>p.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,0),3010);
});
test('500 mixed PBR and layer3 additions to 250 sectors retain all derived groups',()=>{
 const f=fixtures(),ops=[];
 for(let i=0;i<250;i++){
  const sectorId='s'+i,basePlacementId='b'+i;
  ops.push({...f.operation,type:'set_layer2_surface',sectorId,basePlacementId,assetId:'PBR'});
  ops.push({...f.operation,sectorId,basePlacementId,placementId:'ERD-EDIT-'+i.toString(16).padStart(8,'0')+'-1234-1234-1234-123456789abc'});
 }
 const next=applyOperations(f.world,f.registry,f.sectors,f.roads,ops);
 const idx=buildRuntimeIndex(next,f.registry,'a'.repeat(40));
 for(let i=0;i<250;i++){
  assert.ok(idx.sectors[i].materialIds.includes('PBR'));
  assert.equal(idx.sectors[i].groups.find(g=>g.assetId==='GRASS').candidateCount,1);
 }
 assert.equal(next.basePlacements.reduce((n,b)=>n+b.surfaceObjectPlacements.filter(p=>p.assetId==='ERD_FOREST_TEXTURE_CLUSTER_V1').length,0),3010);
});
test('500 operations with invalid final PBR asset abort before any Git writes',async()=>{
 const f=fixtures(),m=mockGit(f),op={...f.operation,type:'set_layer2_surface',assetId:'PBR'};
 const operations=[...Array.from({length:499},()=>({...op})),{...op,assetId:'BAD'}];
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations,fetchImpl:m.mock}),/正式合格済みPBR素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('500 operations with invalid final layer3 coordinate abort before Git writes',async()=>{
 const f=fixtures(),m=mockGit(f),op={...f.operation,type:'set_layer2_surface',assetId:'PBR'};
 const operations=[...Array.from({length:499},()=>({...op})),{...f.operation,localZ:999}];
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations,fetchImpl:m.mock}),/配置座標・倍率・角度/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});

test('batch rejects a mismatched base placement ID after valid PBR edit with zero writes',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,basePlacementId:'b42'}],fetchImpl:m.mock}),/区画またはベースID/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});
test('batch rejects layer3 update with mismatched asset ID after valid PBR edit',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'update_layer3_object',assetId:'PBR'}],fetchImpl:m.mock}),/既存保護配置/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].surfaceObjectPlacements.some(p=>p.placementId===f.operation.placementId),false);
});
test('batch rejects layer3 removal with mismatched asset ID after valid addition',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'remove_layer3_object',assetId:'PBR'}],fetchImpl:m.mock}),/既存保護配置/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});
test('batch rejects edit of another sector placement ID after valid PBR edit',async()=>{
 const f=fixtures(),m=mockGit(f);
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},{...f.operation,type:'update_layer3_object',placementId:'forest42',assetId:'ERD_FOREST_TEXTURE_CLUSTER_V1'}],fetchImpl:m.mock}),/既存保護配置/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].faces.top.materials[0].assetId,'ORIGINAL');
});

test('batch rejects a PBR surface without normal map after a valid layer3 edit',async()=>{
 const f=fixtures(),m=mockGit(f);
 f.registry.items.find(a=>a.id==='PBR').pbrMaps.normal='';
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'set_layer2_surface',assetId:'PBR'}],fetchImpl:m.mock}),/正式合格済みPBR素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
 assert.equal(f.world.basePlacements[41].surfaceObjectPlacements.some(p=>p.placementId===f.operation.placementId),false);
});
test('batch rejects a PBR surface without roughness map after a valid layer3 edit',async()=>{
 const f=fixtures(),m=mockGit(f);
 delete f.registry.items.find(a=>a.id==='PBR').pbrMaps.roughness;
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'set_layer2_surface',assetId:'PBR'}],fetchImpl:m.mock}),/正式合格済みPBR素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});
test('batch rejects a PBR surface without base color map after a valid layer3 edit',async()=>{
 const f=fixtures(),m=mockGit(f);
 f.registry.items.find(a=>a.id==='PBR').pbrMaps.baseColor=null;
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'set_layer2_surface',assetId:'PBR'}],fetchImpl:m.mock}),/正式合格済みPBR素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});
test('batch rejects PBR surface missing placement approval after valid layer3 edit',async()=>{
 const f=fixtures(),m=mockGit(f);
 f.registry.items.find(a=>a.id==='PBR').placementReady=false;
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation,{...f.operation,type:'set_layer2_surface',assetId:'PBR'}],fetchImpl:m.mock}),/正式合格済みPBR素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});

test('layer3 addition rejects a registry asset with approved=false after valid PBR edit',async()=>{
 const f=fixtures(),m=mockGit(f);f.registry.items.find(a=>a.id==='GRASS').approved=false;
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},f.operation],fetchImpl:m.mock}),/正式合格済み第3層素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});
test('layer3 addition rejects a registry asset with photorealApproved=false after valid PBR edit',async()=>{
 const f=fixtures(),m=mockGit(f);f.registry.items.find(a=>a.id==='GRASS').photorealApproved=false;
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},f.operation],fetchImpl:m.mock}),/正式合格済み第3層素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});
test('layer3 addition rejects a registry asset with placementReady=false after valid PBR edit',async()=>{
 const f=fixtures(),m=mockGit(f);f.registry.items.find(a=>a.id==='GRASS').placementReady=false;
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},f.operation],fetchImpl:m.mock}),/正式合格済み第3層素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});
test('layer3 addition rejects wrong asset type pbr_surface after valid PBR edit',async()=>{
 const f=fixtures(),m=mockGit(f);f.registry.items.find(a=>a.id==='GRASS').assetType='pbr_surface';
 await assert.rejects(saveBaseTransaction({token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[{...f.operation,type:'set_layer2_surface',assetId:'PBR'},f.operation],fetchImpl:m.mock}),/正式合格済み第3層素材/);
 assert.equal(m.calls.filter(c=>c.method!=='GET').length,0);
});

test('road topology rejects a duplicated stage identifier',()=>{
 const f=fixtures();f.roads.stages.push({...f.roads.stages[0]});
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/道路ステージID\/区画\/座標不正/);
});
test('road topology rejects a disconnected road endpoint after otherwise valid geometry',()=>{
 const f=fixtures();f.roads.roads[0].centerline[1].x=255;
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/道路端点とステージ座標不一致/);
});
test('road topology rejects a zero-length interior road segment',()=>{
 const f=fixtures();f.roads.roads[0].centerline.splice(1,0,{x:0,z:0});
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/道路中心線に長さ0の区間/);
});
test('road topology rejects a road with invalid guardrail pitch',()=>{
 const f=fixtures();f.roads.roads[0].guardrailPitchM=0;
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/道路寸法\/中心線不正/);
});

test('road topology rejects a duplicate road identifier',()=>{
 const f=fixtures();f.roads.roads[1].id=f.roads.roads[0].id;
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/道路接続ID不正/);
});
test('road topology rejects missing road source stage',()=>{
 const f=fixtures();f.roads.roads[0].fromStageId='missing';
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/道路接続ID不正/);
});
test('road topology rejects same source and destination stage',()=>{
 const f=fixtures();f.roads.roads[0].toStageId=f.roads.roads[0].fromStageId;
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/道路接続ID不正/);
});
test('road topology rejects a non-finite centerline point',()=>{
 const f=fixtures();f.roads.roads[0].centerline[0].x=Infinity;
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/道路寸法\/中心線不正/);
});

test('canonical map rejects duplicate sector IDs before edits',()=>{
 const f=fixtures();f.sectors.sectors[1].id=f.sectors.sectors[0].id;
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画ID重複/);
});
test('canonical map rejects duplicate grid cells before edits',()=>{
 const f=fixtures();f.world.basePlacements[1].geometry.gridIndex=[...f.world.basePlacements[0].geometry.gridIndex];
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画グリッド座標重複/);
});
test('canonical map rejects a missing registered base definition',()=>{
 const f=fixtures();f.world.basePlacements[1].baseDefinitionId='UNKNOWN_BASE';
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/ベース三層不正/);
});
test('canonical map rejects duplicate layer3 placement IDs across sectors',()=>{
 const f=fixtures();f.world.basePlacements[42].surfaceObjectPlacements[0].placementId=f.world.basePlacements[41].surfaceObjectPlacements[0].placementId;
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/第3層ID不正/);
});

test('canonical map rejects a duplicate base placement ID across sectors',()=>{
 const f=fixtures();f.world.basePlacements[1].basePlacementId=f.world.basePlacements[0].basePlacementId;
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画ID不一致/);
});
test('canonical map rejects a missing registered surface material',()=>{
 const f=fixtures();f.world.basePlacements[1].faces.top.materials[0].assetId='UNKNOWN_MATERIAL';
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/未登録面素材/);
});
test('canonical map rejects a missing third layer in a sector',()=>{
 const f=fixtures();f.world.basePlacements[1].layerStack.pop();
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/ベース三層不正/);
});
test('canonical map rejects a malformed third layer placement array',()=>{
 const f=fixtures();f.world.basePlacements[1].surfaceObjectPlacements={};
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/第3層配置配列不正/);
});


test('reject malformed canonical world structure in ten independent regression cases',()=>{
 const cases=[
  ['missing world',f=>{f.world=null}],
  ['missing base placements',f=>{delete f.world.basePlacements}],
  ['empty base placements',f=>{f.world.basePlacements=[]}],
  ['duplicate sector ID',f=>{f.world.basePlacements[1].sectorId='s0'}],
  ['duplicate base placement ID',f=>{f.world.basePlacements[1].basePlacementId='b0'}],
  ['unknown base definition',f=>{f.world.basePlacements[1].baseDefinitionId='MISSING'}],
  ['unknown surface material',f=>{f.world.basePlacements[1].faces.top.materials[0].assetId='MISSING'}],
  ['duplicate placement ID',f=>{f.world.basePlacements[1].surfaceObjectPlacements.push({...f.world.basePlacements[0].surfaceObjectPlacements[0]})}],
  ['missing road',f=>{f.roads.roads.pop()}],
  ['unknown road stage',f=>{f.roads.roads[0].fromStageId='MISSING'}],
 ];
 for(const [name,mutate] of cases){const f=fixtures();mutate(f);assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),undefined,name)}
});

test('canonical layer two faces must contain registered material arrays',()=>{
 for(const mutate of [
  f=>{delete f.world.basePlacements[0].faces},
  f=>{f.world.basePlacements[0].faces={}},
  f=>{f.world.basePlacements[0].faces.top.materials=[]},
  f=>{f.world.basePlacements[0].faces.top.materials=null},
  f=>{f.world.basePlacements[0].faces.top.materials=[null]},
  f=>{f.world.basePlacements[0].faces.side={materials:{}}},
 ]){const f=fixtures();mutate(f);assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads));}
});

test('canonical validation rejects malformed registry arrays and null sector bases with explicit errors',()=>{
 for(const mutate of [
  f=>{delete f.registry.items},
  f=>{f.registry.items=null},
  f=>{f.registry.items={}},
 ]){
  const f=fixtures();mutate(f);
  assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/登録マスタ配列不正/);
 }
 for(const bad of [null,undefined,[],false]){
  const f=fixtures();f.world.basePlacements[0]=bad;
  assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画ベース定義不正/);
 }
});

test('canonical layer three rejects duplicate asset IDs and missing registry shape before mutations',()=>{
 const f=fixtures();
 f.registry.items.push({...f.registry.items[0]});
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/登録ID不正/);
 const g=fixtures();
 g.registry.items=[];
 assert.throws(()=>assertCanonical(g.world,g.registry,g.sectors,g.roads),/ベース三層不正/);
});
test('canonical road topology rejects nonfinite endpoints and zero-length segments',()=>{
 for(const mutate of [
  f=>{f.roads.stages[0].x=Infinity},
  f=>{f.roads.roads[0].centerline[0].x=Infinity},
  f=>{f.roads.roads[0].centerline.splice(1,0,{x:0,z:0})},
  f=>{f.roads.roads[0].widthM=0},
 ]){
  const f=fixtures();mutate(f);
  assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads));
 }
});

test('canonical 800-sector plan indices must match each saved base grid coordinate',()=>{
 const f=fixtures();
 f.sectors.sectors.forEach((s,i)=>{s.index=[i%40,Math.floor(i/40)]});
 assert.doesNotThrow(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads));
 f.sectors.sectors[41].index=[2,1];
 f.sectors.sectors[42].index=[1,1];
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画計画とベース座標不一致/);
});
test('canonical sector grid plan rejects duplicated and out-of-bounds indices',()=>{
 const f=fixtures();
 f.sectors.sectors.forEach((s,i)=>{s.index=[i%40,Math.floor(i/40)]});
 f.sectors.sectors[41].index=[0,0];
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画計画グリッド座標重複/);
 f.sectors.sectors[41].index=[40,0];
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画計画グリッド座標不正/);
});
test('canonical sector plan rejects partially missing grid indices',()=>{
 const f=fixtures();
 f.sectors.sectors[0].index=[0,0];
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画計画グリッド座標欠落/);
});

test('base grid stays within 40x20 even when synthetic sector plan omits indices',()=>{
 const f=fixtures();
 f.world.basePlacements[41].geometry.gridIndex=[40,1];
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画ベース座標が40×20範囲外/);
 f.world.basePlacements[41].geometry.gridIndex=[1,20];
 assert.throws(()=>assertCanonical(f.world,f.registry,f.sectors,f.roads),/区画ベース座標が40×20範囲外/);
});
