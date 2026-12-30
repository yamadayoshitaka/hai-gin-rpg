// The request is not a second source of truth. Apply only to the existing 2D base data.
import {validateBasePlacements} from './layer-placement-contract.mjs';
export const LAYER3_PATCH_SCHEMA='dev2-layer3-top-edit-v1';
const sha=v=>typeof v==='string'&&/^[0-9a-f]{64}$/.test(v);
const plain=o=>o!==null&&typeof o==='object'&&!Array.isArray(o);
const exactKeys=(o,required)=>plain(o)&&Object.keys(o).length===required.length&&required.every(k=>Object.hasOwn(o,k));
const validId=s=>typeof s==='string'&&s.length>0&&s.length<=128;
export async function sha256Text(text){
 const data=new TextEncoder().encode(text),digest=await globalThis.crypto.subtle.digest('SHA-256',data);
 return Array.from(new Uint8Array(digest),n=>n.toString(16).padStart(2,'0')).join('');
}
export function editableTopAssets(bases,registry){
 // Only assets already present in this top-layer runtime, with their registered trunk collider.
 const used=new Set(bases.basePlacements.flatMap(b=>b.surfaceObjectPlacements.map(s=>s.assetId)));
 return registry.items.filter(i=>used.has(i.id)&&i.placementReady===true&&!i.materialOnly&&
  !['deleted','disabled','retired','rejected'].includes(i.status)&&i.temporaryApproval===true&&
  typeof(i.activeModel??i.candidateModel)==='string'&&
  i.collisionComponents?.some(c=>c.shape==='registered_trunk_radius'));
}
export function applyLayer3Patch(bases,registry,request,{baseSha256,registrySha256}){
 if(!exactKeys(request,['schema','baseSha256','registrySha256','operations'])||request.schema!==LAYER3_PATCH_SCHEMA||
 !sha(request.baseSha256)||!sha(request.registrySha256)||request.baseSha256!==baseSha256||request.registrySha256!==registrySha256)
  throw Error('元の2D正本または登録マスタが変更されています。再読込してください');
 if(!Array.isArray(request.operations)||request.operations.length<1||request.operations.length>1000)throw Error('不正な操作数');
 validateBasePlacements(bases,registry);
 const eligible=new Set(editableTopAssets(bases,registry).map(i=>i.id));
 const byBase=new Map(bases.basePlacements.map((b,i)=>[b.basePlacementId,i]));
 const used=new Set(bases.basePlacements.flatMap(b=>b.surfaceObjectPlacements.map(s=>s.placementId)));
 const touched=new Set();
 const next={...bases,basePlacements:bases.basePlacements.slice()},changed=new Set();
 for(const op of request.operations){
  if(!plain(op)||!validId(op.basePlacementId)||!validId(op.placementId))throw Error('不正な配置ID');
  const operationKey=JSON.stringify([op.basePlacementId,op.placementId]);
  if(touched.has(operationKey))throw Error('同一配置IDへの複数操作は禁止（保存後に再編集してください）');
  touched.add(operationKey);
  const i=byBase.get(op.basePlacementId);if(i===undefined)throw Error('未登録ベース');
  const base=next.basePlacements[i];
  if(!changed.has(i)){next.basePlacements[i]={...base,surfaceObjectPlacements:base.surfaceObjectPlacements.slice()};changed.add(i);}
  const sites=next.basePlacements[i].surfaceObjectPlacements;
  const j=sites.findIndex(s=>s.placementId===op.placementId);
  const explicit=(s)=>Number.isFinite(s.x)&&Number.isFinite(s.z)&&s.placementRegionUV==null;
  const position=(x,z)=>{
   const [sx,sz]=base.geometry.gridIndex,[w,h]=base.geometry.sizeM;
   // Match existing runtime's 0.1 m edge margin, no silent reposition.
   if(!Number.isFinite(x)||!Number.isFinite(z)||x<sx*w+.1||x>(sx+1)*w-.1||z<sz*h+.1||z>(sz+1)*h-.1)throw Error('上面区画外の座標');
  };
  if(op.type==='add'){
   if(!exactKeys(op,['type','basePlacementId','placementId','assetId','x','z'])||used.has(op.placementId)||!eligible.has(op.assetId))throw Error('未登録/未対応/重複の追加');
   position(op.x,op.z);used.add(op.placementId);
   sites.push({placementId:op.placementId,assetId:op.assetId,x:op.x,z:op.z,scale:1,rotationY:0,countCandidates:1,approval:'provisional',source:'2d_editor'});
  }else if(op.type==='move'){
   if(!exactKeys(op,['type','basePlacementId','placementId','x','z'])||j<0||!explicit(sites[j])||!eligible.has(sites[j].assetId))throw Error('移動不可の配置（領域植林・未対応資産を含む）');
   position(op.x,op.z);sites[j]={...sites[j],x:op.x,z:op.z};
  }else if(op.type==='delete'){
   if(!exactKeys(op,['type','basePlacementId','placementId'])||j<0||!eligible.has(sites[j].assetId))throw Error('削除対象がありません');
   sites.splice(j,1); // never reuse deleted IDs in a single transaction
  }else throw Error('未対応の操作');
 }
 const audit=validateBasePlacements(next,registry);
 return {bases:next,audit,changedBases:changed.size};
}
