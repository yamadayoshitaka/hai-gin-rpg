import {loadApprovedRuntimeObject} from './object-runtime-loader.mjs';
import {fetchVerifiedRuntimeGlb} from './object-runtime-verified-fetch.mjs';

/** Runtime-only bridge: verify approved GLB bytes before invoking the 3D parser. */
export async function loadVerifiedApprovedObject({registry,transfers,objectId,baseUrl,parseGlb,fetchImpl,cryptoImpl}){
 if(typeof parseGlb!=='function')throw new TypeError('parseGlb callback required');
 return loadApprovedRuntimeObject({
  registry,transfers,objectId,baseUrl,
  loadModel:async(url,context)=>{
   const bytes=await fetchVerifiedRuntimeGlb(url,{sha256:context.sha256,fetchImpl,cryptoImpl});
   return parseGlb(bytes,context);
  }
 });
}
