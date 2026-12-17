// Browser-local four-view reference storage. Original bytes are retained.
export const VIEWS=Object.freeze(["front","right","back","left"]);
const validId=id=>typeof id==="string"&&/^[a-zA-Z0-9_-]{1,100}$/.test(id);
function openDB(){return new Promise((resolve,reject)=>{const r=indexedDB.open("silver-reign-universal-model-v1",1);r.onupgradeneeded=()=>r.result.createObjectStore("references",{keyPath:"key"});r.onsuccess=()=>resolve(r.result);r.onerror=()=>reject(r.error);});}
async function operation(mode,fn){const db=await openDB();try{return await new Promise((resolve,reject)=>{const tx=db.transaction("references",mode);let request;tx.oncomplete=()=>resolve(request.result);tx.onabort=()=>reject(tx.error||Error("transaction aborted"));tx.onerror=()=>reject(tx.error);try{request=fn(tx.objectStore("references"));}catch(e){tx.abort();reject(e);}});}finally{db.close();}}
function key(id,view){if(!validId(id)||!VIEWS.includes(view))throw Error("invalid model or view");return id+":"+view;}
export async function putReference(id,view,file){
 const k=key(id,view);
 if(!(file instanceof Blob)||!["image/png","image/jpeg","image/webp"].includes(file.type)||file.size===0||file.size>32*1024*1024)throw Error("PNG/JPEG/WebP up to 32 MiB required");
 const bitmap=await createImageBitmap(file);let width,height;try{width=bitmap.width;height=bitmap.height;if(width<32||height<32||width*height>64000000)throw Error("invalid image dimensions");}finally{bitmap.close();}
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",await file.arrayBuffer())),b=>b.toString(16).padStart(2,"0")).join("");
 const record={key:k,modelId:id,view,blob:file,name:file.name||view,mime:file.type,width,height,bytes:file.size,sha256:hash,updatedAt:new Date().toISOString()};
 await operation("readwrite",s=>s.put(record));return record;
}
export async function getReference(id,view){return (await operation("readonly",s=>s.get(key(id,view))))??null;}
export async function deleteReference(id,view){await operation("readwrite",s=>s.delete(key(id,view)));}
export async function getReferenceSet(id){const records=await Promise.all(VIEWS.map(v=>getReference(id,v)));return {modelId:id,complete:records.every(Boolean),missing:VIEWS.filter((v,i)=>!records[i]),records:records.filter(Boolean)};}
export async function exportReferenceSet(id){const set=await getReferenceSet(id);if(!set.complete)throw Error("missing views: "+set.missing.join(","));const manifest={version:"1.0",modelId:id,views:set.records.map(({blob,key,...metadata})=>metadata)};return {manifest,files:set.records.map(r=>({view:r.view,blob:r.blob}))};}
