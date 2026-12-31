// DEV2 isolated editor only. No tokens in URLs, logs, storage, or generated commits.
export const REPO = 'yamadayoshitaka/hai-gin-rpg';
export const BRANCH = 'dev2-save-guard-20261231';
export const WORLD_PATH = 'dev2/erindor-natural-base-placements.json';
export const SECTORS_PATH = 'dev2/erindor-800-sectors.json';
export const REGISTRY_PATH = 'dev2/objects/registry.json';
export const ROADS_PATH = 'dev2/erindor-stage-road-network.json';
export const INDEX_PATH = 'dev2/objects/base-runtime-index.json';
export const SHA_RE = /^[0-9a-f]{40}$/;
const ASSET_TYPES = new Set(['procedural_foliage_cluster','procedural_rock_cluster']);
const FOREST = 'ERD_FOREST_TEXTURE_CLUSTER_V1';
const RAIL = 'FIELD_GUARDRAIL_HEWN_MODULAR_V2';
const same = (a,b) => JSON.stringify(a) === JSON.stringify(b);
const encode = s => new TextEncoder().encode(s);
const fail = m => {throw new Error(m)};
export const isApproved = o => o?.placementReady===true && o.approved===true && o.photorealApproved===true;
export const canAdd = o => isApproved(o) && ASSET_TYPES.has(o.assetType) && o.id!==FOREST;
export const canEdit = (p,o) => p?.source==='dev2_base_editor' && p.approval==='approved' && canAdd(o);

export async function digestJSON(obj) {
 const hash=await globalThis.crypto.subtle.digest('SHA-256',encode(JSON.stringify(obj)));
 return [...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,'0')).join('');
}
export async function gitBlobSha(content) {
 const bytes=encode(content),prefix=encode('blob '+bytes.length+'\0');
 const buffer=new Uint8Array(prefix.length+bytes.length);
 buffer.set(prefix);buffer.set(bytes,prefix.length);
 const hash=await globalThis.crypto.subtle.digest('SHA-1',buffer);
 return [...new Uint8Array(hash)].map(b=>b.toString(16).padStart(2,'0')).join('');
}
export function assertRoadTopology(roads,sectorIds){
 if(!Array.isArray(roads?.stages)||!Array.isArray(roads?.roads))fail('道路ステージ定義不正');
 const stages=new Map(),roadIds=new Set();
 for(const stage of roads.stages){
  if(typeof stage?.id!=='string'||!stage.id||stages.has(stage.id)||!sectorIds.has(stage.sectorId)||![stage.x,stage.z].every(Number.isFinite))fail('道路ステージID/区画/座標不正');
  stages.set(stage.id,stage);
 }
 for(const road of roads.roads){
  if(typeof road?.id!=='string'||!road.id||roadIds.has(road.id)||!stages.has(road.fromStageId)||!stages.has(road.toStageId)||road.fromStageId===road.toStageId)fail('道路接続ID不正');
  if(!Number.isFinite(road.widthM)||road.widthM<=0||!Number.isFinite(road.guardrailPitchM)||road.guardrailPitchM<=0||!Array.isArray(road.centerline)||road.centerline.length<2||road.centerline.some(p=>!p||![p.x,p.z].every(Number.isFinite)))fail('道路寸法/中心線不正');
  const first=road.centerline[0],last=road.centerline.at(-1),from=stages.get(road.fromStageId),to=stages.get(road.toStageId);
  if(first.x!==from.x||first.z!==from.z||last.x!==to.x||last.z!==to.z)fail('道路端点とステージ座標不一致');
  if(road.centerline.some((p,i)=>i>0&&p.x===road.centerline[i-1].x&&p.z===road.centerline[i-1].z))fail('道路中心線に長さ0の区間');
  roadIds.add(road.id);
 }
 return {stages:stages.size,roads:roadIds.size};
}
export function assertCanonical(world,registry,sectors,roads) {
 if(world?.schemaVersion!=='terrain-layer-stack-v3'||world.basePlacements?.length!==800||sectors?.sectors?.length!==800)fail('800区画正本不一致');
 if(!Array.isArray(registry?.items))fail('登録マスタ配列不正');
 const ids=new Set(),baseIds=new Set(),placementIds=new Set(),gridCells=new Set(),assets=new Map();
 for(const a of registry?.items||[]){if(typeof a?.id!=='string'||!a.id||assets.has(a.id))fail('登録ID不正');assets.set(a.id,a)}
 if(sectors.sectors.some(s=>typeof s?.id!=='string'||!s.id))fail('区画ID不正');
 const sectorIds=new Set(sectors.sectors.map(s=>s.id));
 if(sectorIds.size!==800)fail('区画ID重複');
 // Validate grid identity against the canonical 800-sector plan when indices
 // are provided. Older synthetic QA fixtures without indices remain supported.
 const sectorGrid=new Map(),sectorCells=new Set();
 for(const s of sectors.sectors){
  if(s.index==null)continue;
  if(!Array.isArray(s.index)||s.index.length!==2||!Number.isSafeInteger(s.index[0])||!Number.isSafeInteger(s.index[1])||s.index[0]<0||s.index[0]>=40||s.index[1]<0||s.index[1]>=20)fail('区画計画グリッド座標不正');
  const key=s.index.join(',');
  if(sectorCells.has(key))fail('区画計画グリッド座標重複');
  sectorCells.add(key);sectorGrid.set(s.id,key);
 }
 if(sectorGrid.size!==0&&sectorGrid.size!==800)fail('区画計画グリッド座標欠落');
 let forest=0;
 for(const b of world.basePlacements){
  if(!b||typeof b!=='object'||Array.isArray(b))fail('区画ベース定義不正');
  if(!sectorIds.has(b.sectorId)||ids.has(b.sectorId)||typeof b.basePlacementId!=='string'||!b.basePlacementId||baseIds.has(b.basePlacementId))fail('区画ID不一致');
  ids.add(b.sectorId);baseIds.add(b.basePlacementId);
  const grid=b.geometry?.gridIndex,size=b.geometry?.sizeM;
  if(!Array.isArray(grid)||grid.length!==2||grid.some(v=>!Number.isSafeInteger(v)||v<0)||!Array.isArray(size)||size.length!==2||size.some(v=>!Number.isFinite(v)||v<=0))fail('区画形状不正');
  if(grid[0]>=40||grid[1]>=20)fail('区画ベース座標が40×20範囲外');
  const gridKey=grid.join(',');
  if(sectorGrid.size&&sectorGrid.get(b.sectorId)!==gridKey)fail('区画計画とベース座標不一致');
  if(gridCells.has(gridKey))fail('区画グリッド座標重複');
  gridCells.add(gridKey);
  if(!assets.has(b.baseDefinitionId)||!same(b.layerStack?.map(x=>x.layer),[1,2,3])||!b.layerStack[2].enabled)fail('ベース三層不正');
  if(!b.faces||typeof b.faces!=='object'||Array.isArray(b.faces)||!b.faces.top||!Array.isArray(b.faces.top.materials)||!b.faces.top.materials.length)fail('第2層面素材定義不正');
  for(const f of Object.values(b.faces)){
   if(!f||!Array.isArray(f.materials))fail('第2層面素材定義不正');
   for(const m of f.materials)if(!m||!assets.has(m.assetId))fail('未登録面素材');
  }
  if(b.surfaceObjectPlacements!=null&&!Array.isArray(b.surfaceObjectPlacements))fail('第3層配置配列不正');
  for(const p of b.surfaceObjectPlacements||[]){
   if(typeof p?.placementId!=='string'||!p.placementId||placementIds.has(p.placementId)||!assets.has(p.assetId))fail('第3層ID不正');
   placementIds.add(p.placementId);
   if(p.assetId===FOREST)forest++;
  }
 }
 if(forest!==3010)fail('既存森林3010配置の保護に失敗');
 if(roads?.coordinateSystem!=='WORLD_XZ_METERS'||roads.roads?.length!==105||roads.roads.some(r=>r.guardrailAssetId!==RAIL||!assets.has(r.guardrailAssetId)))fail('道路105区間の保護に失敗');
 assertRoadTopology(roads,sectorIds);
 return {assets,placementIds};
}
function coordinates(b,op) {
 const [sx,sz]=b.geometry.gridIndex,[w,h]=b.geometry.sizeM;
 if(!Number.isSafeInteger(sx)||!Number.isSafeInteger(sz)||sx<0||sz<0||![w,h].every(Number.isFinite)||w<=0||h<=0)fail('区画形状不正');
 const {localX,localZ,scale=1,rotationY=0}=op;
 if(![localX,localZ,scale,rotationY].every(Number.isFinite)||localX<.1||localX>w-.1||localZ<.1||localZ>h-.1||scale<.1||scale>10||rotationY<0||rotationY>Math.PI*2)fail('配置座標・倍率・角度の範囲外');
 const x=sx*w+localX,z=sz*h+localZ;
 if(!Number.isFinite(x)||!Number.isFinite(z)||!Number.isSafeInteger(Math.floor(x))||!Number.isSafeInteger(Math.floor(z)))fail('配置ワールド座標が安全範囲外');
 return {x,z,scale,rotationY};
}
export function applyOperations(world,registry,sectors,roads,operations) {
 const {assets,placementIds}=assertCanonical(world,registry,sectors,roads);
 if(!Array.isArray(operations)||!operations.length||operations.length>500)fail('保存操作数は1〜500件');
 const next=structuredClone(world),bases=new Map(next.basePlacements.map(b=>[b.sectorId,b]));
 for(const op of operations){
  const b=bases.get(op?.sectorId);
  if(!b||b.basePlacementId!==op.basePlacementId)fail('区画またはベースIDが不一致');
  const asset=assets.get(op.assetId);
  if(op.type==='set_layer2_surface'){
   if(!isApproved(asset)||asset.assetType!=='pbr_surface'||!['baseColor','normal','roughness'].every(k=>typeof asset.pbrMaps?.[k]==='string'&&asset.pbrMaps[k].length))fail('正式合格済みPBR素材のみ保存可');
   const mats=b.faces?.top?.materials;
   if(mats?.length!==1||!same(mats[0].regionUV,[0,0,1,1]))fail('複数/部分面素材はこの編集UIの対象外');
   mats[0].assetId=asset.id;
  }else if(op.type==='add_layer3_object'){
   if(!canAdd(asset))fail('正式合格済み第3層素材のみ保存可');
   const transform=coordinates(b,op);
   const id=op.placementId;
   if(typeof id!=='string'||!/^ERD-EDIT-[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/.test(id)||placementIds.has(id))fail('新規配置ID不正または重複');
   placementIds.add(id);b.surfaceObjectPlacements.push({placementId:id,assetId:asset.id,...transform,approval:'approved',source:'dev2_base_editor',countCandidates:1,followBaseHeight:true});
  }else if(op.type==='update_layer3_object'||op.type==='remove_layer3_object'){
   const i=b.surfaceObjectPlacements.findIndex(p=>p.placementId===op.placementId);
   const p=b.surfaceObjectPlacements[i];
   if(!p||!canEdit(p,assets.get(p.assetId))||p.assetId!==op.assetId)fail('既存保護配置または未承認配置の編集/削除は禁止');
   if(op.type==='remove_layer3_object')b.surfaceObjectPlacements.splice(i,1);
   else Object.assign(p,coordinates(b,op));
  }else fail('未対応の編集操作');
 }
 assertCanonical(next,registry,sectors,roads);
 // The existing protected forest and all non-editor placements are byte-for-byte preserved.
 const protectedPlacements=w=>w.basePlacements.map(b=>b.surfaceObjectPlacements.filter(p=>p.source!=='dev2_base_editor'||p.assetId===FOREST));
 if(!same(protectedPlacements(world),protectedPlacements(next)))fail('既存配置保護失敗');
 return next;
}
// Derived metadata only. It never introduces placements and is regenerated atomically on save.
export function buildRuntimeIndex(world,registry,worldBlobSha) {
 if(!SHA_RE.test(worldBlobSha))fail('正本SHA不正');
 const items=new Map(registry.items.map(a=>[a.id,a]));
 if(world?.basePlacements?.length!==800||new Set(world.basePlacements.map(b=>b.sectorId)).size!==800)fail('3D索引の800区画正本不正');
 return {schema:'dev2-base-runtime-index-v1',source:WORLD_PATH,worldBlobSha,sectors:world.basePlacements.map(b=>{
  const groups=new Map();
  for(const p of b.surfaceObjectPlacements){
   const n=p.countCandidates??1;
   if(!Number.isInteger(n)||n<1||n>10000||!items.has(p.assetId))fail('第3層最適化対象不正: '+p.placementId);
   const g=groups.get(p.assetId)||{assetId:p.assetId,placementIds:[],candidateCount:0};
   g.placementIds.push(p.placementId);g.candidateCount+=n;groups.set(p.assetId,g);
  }
  return {sectorId:b.sectorId,basePlacementId:b.basePlacementId,materialIds:[...new Set(Object.values(b.faces).flatMap(f=>(f.materials||[]).map(m=>m.assetId)))],groups:[...groups.values()].sort((a,b)=>a.assetId.localeCompare(b.assetId))};
 })};
}
// Public isolated commit snapshot. No credential is sent to this raw host.
export async function readRevisionJSON(revision,path,fetchImpl=fetch) {
 if(!SHA_RE.test(revision)||![WORLD_PATH,SECTORS_PATH,REGISTRY_PATH,ROADS_PATH,INDEX_PATH].includes(path))fail('不正な参照');
 const r=await fetchImpl('https://raw.githubusercontent.com/'+REPO+'/'+revision+'/'+path,{cache:'no-store',credentials:'omit',redirect:'error'});
 if(!r.ok)fail(path+' HTTP '+r.status);
 return r.json();
}
const base64Utf8 = content=>{
 let s='';const bytes=encode(content);
 for(let i=0;i<bytes.length;i+=8192)s+=String.fromCharCode(...bytes.subarray(i,i+8192));
 return btoa(s);
};
export async function saveBaseTransaction({token,expectedWorldDigest,expectedRegistryDigest,expectedSectorsDigest,expectedRoadsDigest,operations,fetchImpl=fetch}) {
 if(typeof token!=='string'||!token.trim()||!Array.isArray(operations)||!operations.length)fail('認証と保存操作が必要');
 if(![expectedWorldDigest,expectedRegistryDigest,expectedSectorsDigest,expectedRoadsDigest].every(d=>typeof d==='string'&&/^[0-9a-f]{64}$/.test(d)))fail('正本ダイジェストが不正。再読込してください。');
 // Only the fixed repository origin and branch are writable, regardless of any user input.
 const apiPrefix='https://api.github.com/repos/'+REPO;
 async function api(path,{method='GET',body,raw=false}={}){
  const r=await fetchImpl(apiPrefix+path,{method,headers:{Authorization:'Bearer '+token,Accept:raw?'application/vnd.github.raw+json':'application/vnd.github+json','X-GitHub-Api-Version':'2022-11-28',...(body?{'Content-Type':'application/json'}:{})},...(body?{body:JSON.stringify(body)}:{}),cache:'no-store',credentials:'omit',redirect:'error'});
  if(!r.ok)fail('GitHub '+method+' '+path.split('?')[0]+' HTTP '+r.status+(r.status===409||r.status===422?' — 競合の可能性。再読込してください。':''));
  return raw?r.text():r.json();
 }
 const head=(await api('/git/ref/heads/'+BRANCH)).object?.sha;
 if(!SHA_RE.test(head||''))fail('隔離ブランチHEAD不明');
 const raw=path=>api('/contents/'+path+'?ref='+head,{raw:true});
 const [commit,worldText,registryText,sectorsText,roadsText]=await Promise.all([api('/git/commits/'+head),raw(WORLD_PATH),raw(REGISTRY_PATH),raw(SECTORS_PATH),raw(ROADS_PATH)]);
 if(!SHA_RE.test(commit.tree?.sha||''))fail('HEADツリー不明');
 const world=JSON.parse(worldText),registry=JSON.parse(registryText),sectors=JSON.parse(sectorsText),roads=JSON.parse(roadsText);
 if(await digestJSON(world)!==expectedWorldDigest||await digestJSON(registry)!==expectedRegistryDigest||await digestJSON(sectors)!==expectedSectorsDigest||await digestJSON(roads)!==expectedRoadsDigest)fail('読み込み後に正本/マスタ/区画/道路が変更されました。再読込してください。');
 const next=applyOperations(world,registry,sectors,roads,operations);
 if(same(world,next))fail('変更なし');
 const worldJSON=JSON.stringify(next,null,2)+'\n',worldSha=await gitBlobSha(worldJSON);
 const indexJSON=JSON.stringify(buildRuntimeIndex(next,registry,worldSha))+'\n';
 // Derive both blobs before creating a new commit; do not modify live working branch on failure.
 const upload=async content=>{
  const expected=await gitBlobSha(content);
  const out=await api('/git/blobs',{method:'POST',body:{content:base64Utf8(content),encoding:'base64'}});
  if(out.sha!==expected)fail('Git blob SHA不一致');
  return out.sha;
 };
 const [worldBlob,indexBlob]=await Promise.all([upload(worldJSON),upload(indexJSON)]);
 const tree=await api('/git/trees',{method:'POST',body:{base_tree:commit.tree.sha,tree:[{path:WORLD_PATH,mode:'100644',type:'blob',sha:worldBlob},{path:INDEX_PATH,mode:'100644',type:'blob',sha:indexBlob}]}});
 if(!SHA_RE.test(tree.sha||''))fail('Git tree SHA不正');
 const created=await api('/git/commits',{method:'POST',body:{message:'feat(dev2): save canonical 2D base and derive runtime index [isolated]',tree:tree.sha,parents:[head]}});
 if(!SHA_RE.test(created.sha||''))fail('Git commit SHA不正');
 // Fast-forward only. A competing branch commit will make this update fail rather than be lost.
 const latest=(await api('/git/ref/heads/'+BRANCH)).object?.sha;
 if(latest!==head)fail('ブランチ更新競合。再読込してください。');
 const moved=await api('/git/refs/heads/'+BRANCH,{method:'PATCH',body:{sha:created.sha,force:false}});
 if(moved.object?.sha!==created.sha)fail('保存コミット照合失敗');
 // Verify both canonical files at the committed revision before reporting a successful save.
 // The revision is immutable; this read-back is not affected by later branch pushes.
 const [savedWorld,savedIndex]=await Promise.all([
  api('/contents/'+WORLD_PATH+'?ref='+created.sha),
  api('/contents/'+INDEX_PATH+'?ref='+created.sha)
 ]);
 if(savedWorld.sha!==worldBlob||savedIndex.sha!==indexBlob)fail('保存後の正本・3D索引照合失敗。コミット '+created.sha+' を確認してください。');
 const finalHead=(await api('/git/ref/heads/'+BRANCH)).object?.sha;
 if(finalHead!==created.sha)fail('保存後に開発ブランチが更新されました。最新を再読込してください。保存コミット: '+created.sha);
 return {revision:created.sha,worldBlobSha:worldBlob,indexBlobSha:indexBlob,world:next,registry};
}
