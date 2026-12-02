const {chromium}=require('playwright'),assert=require('node:assert/strict'),path=require('node:path'),fs=require('node:fs');
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:820,height:760},acceptDownloads:true});
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',route=>route.fulfill({path:path.resolve('node_modules/three',new URL(route.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/glb-viewer.html?legacyCast=1',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>window.__glbViewerReady&&document.querySelector('#castFace')?.options.length===23);
 await page.click('#candidateMale');await page.waitForFunction(()=>document.querySelector('#batchStatus')?.textContent.includes('P19生成停止'));
 const source=await page.evaluate(async()=>{
  const {registerMaster}=await import('./src/hero-master-v781.js?v=7.8.27'),{createCastHead}=await import('./src/cast-face-model-v779.js'),{GLTFLoader}=await import('three/addons/loaders/GLTFLoader.js'),{GLTFExporter}=await import('three/addons/exporters/GLTFExporter.js');
  const c=await createCastHead(new GLTFLoader(),'commander-female');try{const blob=new Blob([await new GLTFExporter().parseAsync(c.root,{binary:true,onlyVisible:true})]);const r=await registerMaster(new GLTFLoader(),'female',{name:'E106_HERO_WITH_HAIR.glb',blob,sourceModelId:'P15_FIXTURE_NOT_E106'});return r.revision}finally{c.dispose()}
 });
 await page.click('#candidateMale');await page.waitForFunction(()=>document.querySelector('#batchStatus')?.textContent.includes('P19 未承認試作 '),{},{timeout:600000});
 assert.match(await page.locator('#batchStatus').textContent(),/P19 未承認試作 3\/3/);
 fs.mkdirSync('p10-face-qa',{recursive:true});const controls=page.locator('#castControls');if(!(await controls.evaluate(el=>el.open)))await controls.locator(':scope > summary').click();
 const rows=[];
 for(const id of ['commander-male','garan','shion']){
  const row=await page.evaluate(async id=>{const {registeredHero}=await import('./src/hero-master-v781.js?v=7.8.27');const r=await registeredHero(id);return {id,name:r.name,validation:r.validation,bytes:r.blob.size}},id);rows.push(row);
  assert.equal(row.validation.sourceRevision,source);assert(row.validation.fullFace);assert(row.validation.eyeUVPreserved);assert.equal(row.validation.hairOnly,false);
  const f=row.validation.faceRegression;assert(f.landmarks.length>=15);assert(f.afterRms<=f.beforeRms+1e-6);assert(f.minJac>.30);assert.equal(Object.keys(f.views).length,4);assert(f.sourceHash.length===64);
  const proj=row.validation.projection;assert.equal(proj.provenance,'generated-turnaround');assert.equal(Object.keys(proj.views).length,4);assert(proj.history.at(-1).loss<=proj.history[0].loss);assert.equal(proj.releaseApproved,false);assert.equal(row.validation.releaseApproved,false);
  for(const v of Object.values(proj.views))assert(v.union>0&&v.iou>=0&&v.iou<=1);
  if(id==='garan'){assert.equal(row.validation.beardRepair.boundsCheck.violations,0);assert.equal(Object.keys(row.validation.beardProjection.views).length,4)}
  assert(row.validation.hairMeshes>=2);assert(row.validation.sourceFaceMorphs.every(n=>row.validation.morphs.includes(n)));
  await page.selectOption('#castFace',id);const dl=page.waitForEvent('download',{timeout:90000});await page.click('#batchFaceGlb');const download=await dl;await download.saveAs('p10-face-qa/'+id+'-P19-FIXTURE.glb');
  const bytes=fs.readFileSync('p10-face-qa/'+id+'-P19-FIXTURE.glb');assert.equal(bytes.readUInt32LE(0),0x46546c67);assert.equal(bytes.length,row.bytes);
  await page.click('#castFaceLoad');await page.waitForFunction(name=>document.querySelector('#stats')?.textContent.includes(name)&&document.querySelector('#status')?.textContent.includes('読み込み完了'),row.name,{timeout:90000});
  for(const angle of ['0','45','90','180','top']){await page.click('#angles [data-view="'+angle+'"]');await page.locator('#stage').screenshot({path:'p10-face-qa/'+id+'-'+angle+'.png'})}
 }
 fs.writeFileSync('p10-face-qa/report.json',JSON.stringify({scope:'P19 whole-face four-view regression on fixture with E106 filename ONLY; actual E106 unavailable; visual approval pending',rows},null,2));console.log('PASS three P19 fixture GLBs and five-view renders');
 }finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
