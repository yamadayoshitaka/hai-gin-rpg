import {chromium} from 'playwright';
import http from 'node:http';
import fs from 'node:fs/promises';
import path from 'node:path';
const root=process.cwd();
const server=http.createServer(async(req,res)=>{
 try{
 const p=path.resolve(root,'.'+new URL(req.url,'http://localhost').pathname);
 if(!p.startsWith(root+path.sep))throw Error('Invalid path');
 res.setHeader('Content-Type',p.endsWith('.js')||p.endsWith('.mjs')?'text/javascript':p.endsWith('.json')?'application/json':'application/octet-stream');
 res.end(await fs.readFile(p));
 }catch{res.statusCode=404;res.end()}
});
await new Promise(r=>server.listen(0,'127.0.0.1',r));
let browser;
try{
 browser=await chromium.launch({headless:true});
 const page=await browser.newPage();
 await page.route('**/export.html',r=>r.fulfill({contentType:'text/html',body:'<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js"}}</script>'}));
 await page.goto('http://127.0.0.1:'+server.address().port+'/export.html');
 for(const c of ['lucia','altea']){
 const downloadPromise=page.waitForEvent('download',{timeout:180000});
 await page.evaluate(async c=>{
 const THREE=await import('three');
 const {GLTFExporter}=await import('/node_modules/three/examples/jsm/exporters/GLTFExporter.js');
 const {parseGroom}=await import('/tools/modular-groom/p607-groom.mjs');
 const {assembleCharacterHair}=await import('/tools/modular-groom/p607-character.mjs');
 const {exportModularHair}=await import('/tools/modular-groom/p607-export.mjs');
 const meta=await fetch('/output/'+c+'-groom.json').then(r=>r.json());
 const b=await fetch('/output/'+c+'-groom.bin').then(r=>r.arrayBuffer());
 const {groups,base}=assembleCharacterHair(c,parseGroom(meta,b));
 const glb=await exportModularHair(THREE,GLTFExporter,groups,base);
 const url=URL.createObjectURL(new Blob([glb],{type:'model/gltf-binary'}));
 const a=document.createElement('a');a.href=url;a.download=c+'-P607.glb';document.body.appendChild(a);a.click();
 },c);
 const download=await downloadPromise;
 await download.saveAs('output/'+c+'-P607.glb');
 const stat=await fs.stat('output/'+c+'-P607.glb');console.log(c,stat.size,'GLB bytes');
 }
}finally{await browser?.close();server.close()}
