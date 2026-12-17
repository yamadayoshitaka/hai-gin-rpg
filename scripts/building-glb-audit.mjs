import fs from 'node:fs/promises';
import http from 'node:http';
import path from 'node:path';
import {chromium} from 'playwright';
const root=process.cwd();
const server=http.createServer(async(req,res)=>{
 try{
  const pathname=new URL(req.url,'http://localhost').pathname;
  if(pathname==='/'){res.setHeader('Content-Type','text/html');res.end('<script type="importmap">{"imports":{"three":"/node_modules/three/build/three.module.js","three/addons/":"/node_modules/three/examples/jsm/"}}</script>');return;}
  const file=path.resolve(root,'.'+decodeURIComponent(pathname));
  if(!file.startsWith(root+path.sep)){res.writeHead(403).end();return;}
  res.setHeader('Content-Type',/\.m?js$/.test(file)?'text/javascript':'application/json');
  res.end(await fs.readFile(file));
 }catch{res.writeHead(404).end();}
});
await new Promise(resolve=>server.listen(0,'127.0.0.1',resolve));
let browser;
try{
 browser=await chromium.launch({headless:true});
 const page=await browser.newPage();
 await page.goto('http://127.0.0.1:'+server.address().port);
 const results=await page.evaluate(async()=>{
  const T=await import('three');
  const {GLTFExporter}=await import('three/addons/exporters/GLTFExporter.js');
  const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');
  const {compileBuilding,createBuildingModel,disposeBuildingModel}=await import('/src/building-compiler.mjs');
  const master=await fetch('/data/map-studio/objects.json').then(r=>r.json());
  const results=[];
  const count=o=>{let calls=0,instances=0;o.traverse(n=>{if(n.isMesh){calls++;instances+=n.isInstancedMesh?n.count:1}});return {calls,instances}};
  const check=(ok,message)=>{if(!ok)throw Error(message)};
  for(const o of master.objects.filter(o=>o.model?.type==='building-assembly')){
   const c=compileBuilding(master,o.id),raw=createBuildingModel(T,master,c,false),opt=createBuildingModel(T,master,c,true);
   const before=count(raw),after=count(opt);
   check(before.instances===after.instances&&after.calls===c.stats.drawCallsAfter,o.id+' compile regression');
   const bytes=await new GLTFExporter().parseAsync(opt,{binary:true});
   const loaded=await new GLTFLoader().parseAsync(bytes,'');
   const saved=count(loaded.scene);
   check(saved.calls===after.calls&&saved.instances===after.instances,o.id+' GLB instancing regression');
   raw.updateMatrixWorld(true);loaded.scene.updateMatrixWorld(true);
   const a=new T.Box3().setFromObject(raw),b=new T.Box3().setFromObject(loaded.scene);
   check(a.min.distanceTo(b.min)<.001&&a.max.distanceTo(b.max)<.001,o.id+' bounds regression');
   results.push({id:o.id,before,after,saved,bytes:bytes.byteLength,reductionPercent:100*(1-after.calls/before.calls)});
   disposeBuildingModel(raw);disposeBuildingModel(opt);disposeBuildingModel(loaded.scene);
  }
  check(results.length>0,'No buildings tested');return results;
 });
 await fs.writeFile('building-audit.json',JSON.stringify(results,null,2));console.log(JSON.stringify(results,null,2));
}finally{await browser?.close();await new Promise(resolve=>server.close(resolve));}
