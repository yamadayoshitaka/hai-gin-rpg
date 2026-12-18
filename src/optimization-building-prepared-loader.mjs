import {createBuildingPreparedManifest,BUILDING_PREPARED_VERSION} from './optimization-building-prepared-format.mjs';
import {createPreparedBuildingMeshBuilder} from './optimization-building-prepared-mesh.mjs';

export function loadPreparedBuildingBuilder(T,baked,manifest,sourceRevision){
 if(!manifest)return {builder:null,reason:'missing-manifest'};
 if(typeof sourceRevision!=='string'||!sourceRevision||manifest.version!==BUILDING_PREPARED_VERSION||manifest.sourceRevision!==sourceRevision)return {builder:null,reason:'stale-manifest'};
 try{
  const normalized=createBuildingPreparedManifest(manifest);
  const builder=createPreparedBuildingMeshBuilder(T,baked,normalized,sourceRevision);
  return {builder,reason:null};
 }catch(error){
  return {builder:null,reason:'invalid-manifest',message:String(error.message??error)};
 }
}
