import {createBuildingPreparedManifest,BUILDING_PREPARED_VERSION} from './optimization-building-prepared-format.mjs';
import {createPreparedBuildingMeshBuilder} from './optimization-building-prepared-mesh.mjs';

export function loadPreparedBuildingBuilder(T,baked,manifest,sourceRevision){
 if(!manifest)return {builder:null,reason:'missing-manifest'};
 if(typeof sourceRevision!=='string'||!sourceRevision||manifest.version!==BUILDING_PREPARED_VERSION||manifest.sourceRevision!==sourceRevision)return {builder:null,reason:'stale-manifest'};
 try{
  const normalized=createBuildingPreparedManifest(manifest);
  if(manifest.instanceGroupsVersion===1){
   const source=new Map(manifest.chunks.map(c=>[c.key,c]));
   normalized.instanceGroupsVersion=1;
   for(const chunk of normalized.chunks)chunk.instanceGroups=source.get(chunk.key)?.instanceGroups;
  }
  const builder=createPreparedBuildingMeshBuilder(T,baked,normalized,sourceRevision);
  return {builder,reason:null};
 }catch(error){
  return {builder:null,reason:'invalid-manifest',message:String(error.message??error)};
 }
}

 // Match the exact compiled source, never a nearby region with different coordinates.
let preparedIndexPromise;
export async function fetchPreparedBuildingManifest(baked){
 if(!baked?.placements?.length||!globalThis.crypto?.subtle)return null;
 try{
  const bytes=new TextEncoder().encode(JSON.stringify(baked));
  const digest=await crypto.subtle.digest('SHA-256',bytes);
  const revision=Array.from(new Uint8Array(digest),v=>v.toString(16).padStart(2,'0')).join('');
  const base=new URL('../../generated/prepared-building-regions/',import.meta.url);
  if(!preparedIndexPromise)preparedIndexPromise=fetch(new URL('index.json',base)).then(async r=>r.ok?await r.json():null).catch(()=>null);
  const index=await preparedIndexPromise;
  const file=index?.revisions?.[revision];
  if(typeof file!=='string'||!/^[a-zA-Z0-9_%.-]+\.json$/.test(file))return null;
  const response=await fetch(new URL(file,base));
  if(!response.ok)return null;
  const manifest=await response.json();
  return manifest.sourceRevision===revision&&manifest.instanceGroupsVersion===1?{buildingPreparedManifest:manifest,buildingSourceRevision:revision}:null;
 }catch{return null;}
}
