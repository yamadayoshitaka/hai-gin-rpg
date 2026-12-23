/** Fetch an approved GLB and verify bytes before any 3D parser sees them. */
export async function fetchVerifiedRuntimeGlb(url,{sha256,fetchImpl=fetch,cryptoImpl=globalThis.crypto}={}){
 if(!/^[0-9a-f]{64}$/.test(sha256??''))throw new Error('APPROVED_MODEL_DIGEST_MISSING_OR_INVALID');
 if(!cryptoImpl?.subtle?.digest)throw new Error('SHA256_UNAVAILABLE');
 const response=await fetchImpl(url,{cache:'no-store',credentials:'same-origin'});
 if(!response.ok)throw new Error('APPROVED_MODEL_FETCH_FAILED');
 const bytes=await response.arrayBuffer();
 if(bytes.byteLength<24||bytes.byteLength>128*1024*1024)throw new Error('INVALID_GLB_SIZE');
 const view=new DataView(bytes);
 if(view.getUint32(0,true)!==0x46546c67||view.getUint32(4,true)!==2||view.getUint32(8,true)!==bytes.byteLength||view.getUint32(16,true)!==0x4e4f534a||view.getUint32(12,true)<4||view.getUint32(12,true)%4!==0||20+view.getUint32(12,true)>bytes.byteLength)
   throw new Error('INVALID_GLB_HEADER');
 // Validate the GLB container before passing trusted bytes to a renderer.
 const jsonLength=view.getUint32(12,true);
 try {
  const json=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(new Uint8Array(bytes,20,jsonLength)));
  if(!json||typeof json!=='object'||Array.isArray(json)||!json.asset||typeof json.asset.version!=='string'||!/^2(?:\\.|$)/.test(json.asset.version))throw new Error('INVALID_GLB_JSON');
 }catch{throw new Error('INVALID_GLB_JSON');}
 let offset=20+jsonLength;
 if(offset<bytes.byteLength){
  if(offset+8>bytes.byteLength||view.getUint32(offset+4,true)!==0x004e4942)throw new Error('INVALID_GLB_BIN_CHUNK');
  const binLength=view.getUint32(offset,true);
  if(binLength%4!==0||offset+8+binLength!==bytes.byteLength)throw new Error('INVALID_GLB_BIN_CHUNK');
 }
 const actual=Array.from(new Uint8Array(await cryptoImpl.subtle.digest('SHA-256',bytes)),x=>x.toString(16).padStart(2,'0')).join('');
 if(actual!==sha256)throw new Error('APPROVED_MODEL_SHA256_MISMATCH');
 return bytes;
}
