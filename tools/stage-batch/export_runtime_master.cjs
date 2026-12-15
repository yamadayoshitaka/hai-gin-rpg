/* Export the exact current runtime factory, not guessed substitutes.
   A local HTTP server and Chromium are required. No Pages deployment. */
const {chromium}=require('playwright');
const fs=require('node:fs');
const path=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
 const cellSize=Number(process.argv[3]||2.2);assert.ok(Number.isFinite(cellSize)&&cellSize>0);
 const out=process.argv[2]||'runtime-master';fs.mkdirSync(out,{recursive:true});
 const browser=await chromium.launch({headless:true,args:['--disable-dev-shm-usage']});
 try{
  const page=await browser.newPage();
  const errors=[];page.on('pageerror',e=>errors.push(e.message));
  await page.goto('http://127.0.0.1:8765/tools/stage-batch/runtime-master-export.html');
  await page.waitForFunction(()=>window.runtimeMasterExporter||window.runtimeMasterError,{timeout:120000});
  const init=await page.evaluate(()=>({error:window.runtimeMasterError,ids:window.runtimeMasterExporter?.ids}));
  assert.ok(!init.error,init.error);assert.equal(init.ids.length,63);
  const results=[];
  for(const id of init.ids){
   try{
    const item=await page.evaluate(async ({id,cellSize})=>window.runtimeMasterExporter.export(id,cellSize),{id,cellSize});
    const buffer=Buffer.from(item.base64,'base64');assert.equal(buffer.toString('ascii',0,4),'glTF');assert.equal(buffer.readUInt32LE(8),buffer.length);
    const filename=id+'.glb';fs.writeFileSync(path.join(out,filename),buffer);
    delete item.base64;results.push({...item,url:filename,status:'review_only',bytes:buffer.length});
    console.log('GLB',id,item.meshes,item.triangles,buffer.length);
   }catch(e){results.push({id,status:'blocked',error:String(e)});console.error('BLOCKED',id,String(e));}
  }
  fs.writeFileSync(path.join(out,'runtime-master-export.json'),JSON.stringify({source:'src/object-catalog.js#createCatalogObject',cellSize,models:results,browserErrors:errors},null,2));
  assert.equal(results.filter(x=>x.status==='review_only').length,63);
  assert.deepEqual(errors,[]);
 }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
