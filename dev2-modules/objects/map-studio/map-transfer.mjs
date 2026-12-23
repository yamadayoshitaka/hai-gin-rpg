// DEV2 isolated cross-page transfer. IndexedDB avoids sessionStorage's ~5MB quota.
const DB='dev2-map-transfer',STORE='maps';
function openDB(){return new Promise((resolve,reject)=>{const req=indexedDB.open(DB,1);req.onupgradeneeded=()=>req.result.createObjectStore(STORE);req.onsuccess=()=>resolve(req.result);req.onerror=()=>reject(req.error)})}
export async function writeTransfer(key,data){const db=await openDB();try{await new Promise((resolve,reject)=>{const tx=db.transaction(STORE,'readwrite');tx.objectStore(STORE).put(data,key);tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error)})}finally{db.close()}}
export async function readTransfer(key){const db=await openDB();try{return await new Promise((resolve,reject)=>{const tx=db.transaction(STORE,'readonly');const req=tx.objectStore(STORE).get(key);req.onsuccess=()=>resolve(req.result??null);req.onerror=()=>reject(req.error)})}finally{db.close()}}

export async function deleteTransfer(key){const db=await openDB();try{await new Promise((resolve,reject)=>{const tx=db.transaction(STORE,'readwrite');tx.objectStore(STORE).delete(key);tx.oncomplete=resolve;tx.onerror=()=>reject(tx.error)})}finally{db.close()}}

// One shared key derivation; old Erindor transfer remains backward compatible.
export function mapTransferKey(layout='erindor-layout.json'){
 if(!/^[A-Za-z0-9_-]+\.json$/.test(layout))throw Error('invalid layout path');
 return layout==='erindor-layout.json'?'dev2-map-viewer-v2':'dev2-map-viewer-v2:'+layout;
}
