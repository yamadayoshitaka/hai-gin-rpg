import {chromium} from 'playwright';
import {mkdir,writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
const base=process.env.MAP_SERVER_URL||'http://127.0.0.1:4173';
const out='data/map-studio/architecture-textures';
await mkdir(out,{recursive:true});
const browser=await chromium.launch({headless:true});
try{
 const page=await browser.newPage();
 await page.goto(base+'/qa/map-environment-fixture.html');
 const materials=await page.evaluate(async()=>{
 const r=await fetch('/data/map-studio/objects.json');if(!r.ok)throw Error('objects master unavailable');
 const {architecturePixelKey}=await import('/src/building-compiler.mjs');
 const master=await r.json();return [...new Map(Object.values(master.architectureMaterials||{}).map(d=>[architecturePixelKey(d),d]))];
 });
 if(!materials.length)throw Error('No architecture materials');
 const manifest={version:1,entries:{}};
 for(const [key,d] of materials){
 const {N,encoded}=await page.evaluate(async d=>{
 const T=await import('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js');
 const {generateArchitecturePixels}=await import('/src/building-compiler.mjs');
 const {N,albedo,normal,rough}=generateArchitecturePixels(T,d);
 const encode=a=>{let s='';for(let i=0;i<a.length;i+=8192)s+=String.fromCharCode(...a.subarray(i,i+8192));return btoa(s);};
 return {N,encoded:[albedo,normal,rough].map(encode)};
 },d);
 const buffer=Buffer.concat(encoded.map(x=>Buffer.from(x,'base64')));
 if(buffer.length!==N*N*12)throw Error('Invalid pixel length');
 const file=createHash('sha256').update(key).digest('hex')+'.rgba';
 await writeFile(out+'/'+file,buffer);manifest.entries[key]={file,N,bytes:buffer.length};
 }
 await writeFile(out+'/manifest.json',JSON.stringify(manifest,null,2)+'\n');
 console.log('Baked architecture textures:',materials.length);
}finally{await browser.close();}
