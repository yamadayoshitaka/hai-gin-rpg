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
 assert.throws(()=>applyOperations(world,f.registry,f.sectors,f.roads,[f.operation]),/配置ワールド座標が安全範囲外/);
 world.basePlacements[41].geometry.gridIndex=[0,Number.MAX_SAFE_INTEGER];
 assert.throws(()=>applyOperations(world,f.registry,f.sectors,f.roads,[f.operation]),/配置ワールド座標が安全範囲外/);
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

test('GitHub 401/403 permission denials never write blobs, trees, commits or refs',async()=>{
 const f=fixtures();
 const args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation]};
 for(const status of [401,403]){
  const calls=[];
  const denied=async(url,opts)=>{
   assert.ok(url.startsWith('https://api.github.com/repos/'+REPO));
   assert.equal(opts.headers.Authorization,'Bearer ephemeral');
   assert.equal(opts.credentials,'omit');
   calls.push({url,method:opts.method});
   return {ok:false,status};
  };
  await assert.rejects(saveBaseTransaction({...args,fetchImpl:denied}),new RegExp('HTTP '+status));
  assert.equal(calls.length,1,'permission denial must stop at HEAD before any write');
  assert.equal(calls[0].method,'GET');
 }
});

test('403 denied during blob upload does not attempt tree, commit or branch mutation',async()=>{
 const f=fixtures(),m=mockGit(f),args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation]};
 const denied=async(url,opts)=>url.endsWith('/git/blobs')?{ok:false,status:403}:m.mock(url,opts);
 await assert.rejects(saveBaseTransaction({...args,fetchImpl:denied}),/HTTP 403/);
 assert.equal(m.calls.filter(c=>c.path==='/git/trees'||c.path==='/git/commits'||c.method==='PATCH').length,0);
});

test('rate limits and transient upstream failures preserve fail-closed Git transaction',async()=>{
 const f=fixtures(),args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation]};
 for(const status of [408,429,500,502,503,504]){
  const calls=[];
  const fetchImpl=async(url,opts)=>{calls.push({url,method:opts.method});return {ok:false,status}};
  await assert.rejects(saveBaseTransaction({...args,fetchImpl}),new RegExp('HTTP '+status));
  assert.equal(calls.length,1,'failed HEAD must not proceed to any Git mutation');
  assert.equal(calls[0].method,'GET');
 }
});

test('unexpected response shape and malicious HEAD values fail before any Git writes',async()=>{
 const f=fixtures(),args={token:'ephemeral',expectedWorldDigest:await digestJSON(f.world),expectedRegistryDigest:await digestJSON(f.registry),expectedSectorsDigest:await digestJSON(f.sectors),expectedRoadsDigest:await digestJSON(f.roads),operations:[f.operation]};
 for(const response of [{},{object:{sha:'not-a-git-sha'}},{object:{sha:'a'.repeat(39)}},{object:{sha:'../main'}}]){
  const calls=[];
  const fetchImpl=async(url,opts)=>{calls.push({url,method:opts.method});return {ok:true,status:200,json:async()=>response}};
  await assert.rejects(saveBaseTransaction({...args,fetchImpl}),/隔離ブランチHEAD不明/);
  assert.equal(calls.length,1);
  assert.equal(calls[0].method,'GET');
 }
});
