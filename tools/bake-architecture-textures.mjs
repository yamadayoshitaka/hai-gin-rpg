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
 const entries=await page.evaluate(async()=>{
  const T=await import('https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js');
  const {generateArchitecturePixels,architecturePixelKey}=await import('/src/building-compiler.mjs');
  const r=await fetch('/data/map-studio/objects.json');if(!r.ok)throw Error('objects master unavailable');
  const master=await r.json();const materials=Object.values(master.architectureMaterials||{});if(!materials.length)throw Error('No architecture materials');
  const seen=new Set(),entries=[];
  for(const d of materials){const key=architecturePixelKey(d);if(seen.has(key))continue;seen.add(key);const {N,albedo,normal,rough}=generateArchitecturePixels(T,d);entries.push({key,N,bytes:[...albedo,...normal,...rough]});}
  return entries;
 });
 const manifest={version:1,entries:{}};
 for(const {key,N,bytes} of entries){const buffer=Buffer.from(bytes);if(buffer.length!==N*N*12)throw Error('Invalid pixel length');const file=createHash('sha256').update(key).digest('hex')+'.rgba';await writeFile(out+'/'+file,buffer);manifest.entries[key]={file,N,bytes:buffer.length};}
 await writeFile(out+'/manifest.json',JSON.stringify(manifest,null,2)+'\n');
 console.log('Baked architecture textures:',entries.length);
}finally{await browser.close();}
