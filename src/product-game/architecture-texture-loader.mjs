import {architecturePixelKey,registerArchitecturePixels} from './building-compiler.mjs';
const base=new URL('../../data/map-studio/architecture-textures/',import.meta.url);
let manifestPromise;
const pending=new Map();
async function manifest(){
 if(!manifestPromise)manifestPromise=fetch(new URL('manifest.json',base)).then(async r=>{if(!r.ok)throw Error('Architecture manifest unavailable');const m=await r.json();if(m.version!==1||!m.entries)throw Error('Invalid architecture manifest');return m;}).catch(e=>{manifestPromise=undefined;throw e;});
 return manifestPromise;
}
export async function preloadArchitectureTextures(materials){
 const m=await manifest();let loaded=0,missing=0;
 for(const d of Object.values(materials||{})){
 const key=architecturePixelKey(d),entry=m.entries[key];
 if(!entry){missing++;continue;}
 if(!pending.has(key)){
 const task=(async()=>{if(!/^[a-f0-9]{64}\.rgba$/.test(entry.file))throw Error('Invalid architecture filename');const r=await fetch(new URL(entry.file,base));if(!r.ok)throw Error('Architecture texture unavailable');const bytes=await r.arrayBuffer();if(bytes.byteLength!==entry.bytes)throw Error('Architecture texture length mismatch');registerArchitecturePixels(d,entry.N,bytes);})();
 pending.set(key,task);task.catch(()=>pending.delete(key));
 }
 await pending.get(key);loaded++;
 }
 return {loaded,missing};
}
