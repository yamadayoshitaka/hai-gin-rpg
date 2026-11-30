const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:820,height:760},acceptDownloads:true});
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',route=>route.fulfill({path:path.resolve('node_modules/three',new URL(route.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/glb-viewer.html',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>window.__glbViewerReady&&document.querySelector('#castFace')?.options.length===23);
 assert(await page.locator('#candidateMale').isDisabled(),'old generation must be disabled');
 const fixture=await page.evaluate(async()=>{
  const {createCastHead}=await import('./src/cast-face-model-v779.js');
  const {GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js');
  const {GLTFExporter}=await import('three/addons/exporters/GLTFExporter.js');
  const {registerMaster}=await import('./src/hero-master-v781.js?v=7.8.21');
  const c=await createCastHead(new GLTFLoader(),'commander-female');
  try{
   const original=await new GLTFExporter().parseAsync(c.root,{binary:true,onlyVisible:true});
   const female=await registerMaster(new GLTFLoader(),'female',{name:'QA_FEMALE.glb',blob:new Blob([original])});
   const db=await new Promise((ok,no)=>{const q=indexedDB.open('hai-gin-glb-viewer',1);q.onsuccess=()=>ok(q.result);q.onerror=()=>no(q.error)});
   try{await new Promise((ok,no)=>{const t=db.transaction('models','readwrite'),s=t.objectStore('models');s.put({id:'cast:commander-male',name:'old',blob:new Blob([original]),batchRevision:'old',fullRevision:'old',fullBlob:new Blob(['preserve-full']),saved:true});s.put({id:'cast:lucia',name:'female unchanged',blob:new Blob([original]),batchRevision:'female',saved:true});t.oncomplete=ok;t.onerror=()=>no(t.error)})}finally{db.close()}
   c.root.name='P13_QA_FIXTURE_NOT_A_PRODUCTION_MALE';
   const distinct=await new GLTFExporter().parseAsync(c.root,{binary:true,onlyVisible:true});
   return {original:Array.from(new Uint8Array(original)),distinct:Array.from(new Uint8Array(distinct)),femaleRevision:female.revision};
  }finally{c.dispose()}
 });
 const src=Buffer.from(fixture.distinct);
 await page.locator('#files').setInputFiles({name:'P13_QA_FIXTURE_ONLY.glb',mimeType:'model/gltf-binary',buffer:src});
 await page.waitForFunction(()=>document.querySelector('#stats')?.textContent.includes('P13_QA_FIXTURE_ONLY.glb')&&document.querySelector('#status')?.textContent.includes('読み込み完了'),{},{timeout:90000});
 await page.selectOption('#p13Cast','garan');await page.click('#p13Register');
 await page.waitForFunction(()=>document.querySelector('#batchStatus')?.textContent.includes('登録失敗'),{},{timeout:90000});
 assert((await page.locator('#batchStatus').textContent()).includes('髭'));
 await page.selectOption('#p13Cast','commander-male');await page.click('#p13Register');
 await page.waitForFunction(()=>document.querySelector('#batchStatus')?.textContent.includes('専用GLB試作登録'),{},{timeout:90000});
 const report=await page.evaluate(async()=>{
  const {masterRecord,registeredHero}=await import('./src/hero-master-v781.js?v=7.8.21');
  const r=await registeredHero('commander-male'),f=await masterRecord('female');
  return {female:f.revision,otherFemale:(await registeredHero('lucia')).name,full:await r.fullBlob.text(),fullRevision:r.fullRevision,independent:r.independentCandidate,validation:r.validation,sha:Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',await r.blob.arrayBuffer()))).map(x=>x.toString(16).padStart(2,'0')).join('')};
 });
 assert.equal(report.female,fixture.femaleRevision);assert.equal(report.otherFemale,'female unchanged');assert.equal(report.full,'preserve-full');assert.equal(report.fullRevision,'old');assert(report.independent);assert.equal(report.validation.visualApproval,false);assert.equal(report.sha,require('node:crypto').createHash('sha256').update(src).digest('hex'));
 const dl=page.waitForEvent('download',{timeout:90000});await page.click('#batchFaceGlb');const download=await dl;assert.equal(download.suggestedFilename(),'commander-male_face_with_hair.glb');
 fs.mkdirSync('p10-face-qa',{recursive:true});await download.saveAs('p10-face-qa/intake-FIXTURE-NOT-PRODUCTION.glb');assert(fs.readFileSync('p10-face-qa/intake-FIXTURE-NOT-PRODUCTION.glb').equals(src));
 fs.writeFileSync('p10-face-qa/report.json',JSON.stringify({scope:'P13 exact-byte intake regression only; no production model or visual approval',...report},null,2));
 console.log('PASS P13 old generation disabled, Garan missing beard rejected, independent exact bytes, previous full and female records preserved');
 }finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
