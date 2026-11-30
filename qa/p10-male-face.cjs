const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:820,height:760},acceptDownloads:true});
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',route=>route.fulfill({path:path.resolve('node_modules/three',new URL(route.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/glb-viewer.html',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>window.__glbViewerReady&&document.querySelector('#castFace')?.options.length===23);
 await page.click('#candidateMale');await page.waitForFunction(()=>document.querySelector('#batchStatus')?.textContent.includes('P14専用試作 '),{},{timeout:600000});
 assert.match(await page.locator('#batchStatus').textContent(),/P14専用試作 3\/3/);
 fs.mkdirSync('p10-face-qa',{recursive:true});const controls=page.locator('#castControls');if(!(await controls.evaluate(el=>el.open)))await controls.locator(':scope > summary').click();
 const rows=[];
 for(const id of ['commander-male','garan','shion']){
  const row=await page.evaluate(async id=>{const {registeredHero}=await import('./src/hero-master-v781.js?v=7.8.22');const r=await registeredHero(id);return {id,name:r.name,validation:r.validation,bytes:r.blob.size}},id);rows.push(row);
  assert(row.validation.hairMeshes>=2);assert(row.validation.eyeCount>=2);assert(row.validation.measurements.rows.length>10);if(id==='garan')assert(row.validation.beard);
  await page.selectOption('#castFace',id);const dl=page.waitForEvent('download',{timeout:90000});await page.click('#batchFaceGlb');const download=await dl;await download.saveAs('p10-face-qa/'+id+'-P14-CANDIDATE.glb');
  const bytes=fs.readFileSync('p10-face-qa/'+id+'-P14-CANDIDATE.glb');assert.equal(bytes.readUInt32LE(0),0x46546c67);assert.equal(bytes.length,row.bytes);
  await page.click('#castFaceLoad');await page.waitForFunction(name=>document.querySelector('#stats')?.textContent.includes(name)&&document.querySelector('#status')?.textContent.includes('読み込み完了'),row.name,{timeout:90000});
  for(const angle of ['0','45','90','180','top']){await page.click('#angles [data-view="'+angle+'"]');await page.locator('#stage').screenshot({path:'p10-face-qa/'+id+'-'+angle+'.png'})}
 }
 fs.writeFileSync('p10-face-qa/report.json',JSON.stringify({scope:'actual P14 donor candidates; visual approval pending',rows},null,2));console.log('PASS three P14 actual candidate GLBs and five-view renders');
 }finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
