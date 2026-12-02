const {chromium}=require('playwright'), assert=require('node:assert/strict'), path=require('node:path'), fs=require('node:fs'), crypto=require('node:crypto');
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:411,height:850},acceptDownloads:true});
 page.on('pageerror',e=>console.error('PAGE',e.message));
 page.on('console',m=>{if(m.type()==='error'||m.type()==='warning')console.log('BROWSER',m.type(),m.text().slice(0,1000))});
 page.on('requestfailed',r=>console.log('REQUEST FAILED',r.url(),r.failure()?.errorText));
 page.on('response',r=>{if(/api.github.com|raw.githubusercontent.com/.test(r.url()))console.log('REGISTRY HTTP',r.status(),r.url())});
 fs.mkdirSync('registry-viewer-qa',{recursive:true});
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',r=>r.fulfill({path:path.resolve('node_modules/three',new URL(r.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/glb-viewer.html?cast=shion&qaFrame=1',{waitUntil:'domcontentloaded'});
 try {
 await page.waitForFunction(()=>document.querySelector('#stats')?.textContent.includes('P131')&&document.querySelector('#status')?.textContent.includes('読み込み完了'),{},{timeout:90000});
 } catch(e) {
 const state=await page.evaluate(()=>({ready:window.__glbViewerReady,error:window.__glbViewerLoadError,status:document.querySelector('#status')?.textContent,stats:document.querySelector('#stats')?.textContent,registry:document.querySelector('#faceRegistryStatus')?.textContent,cast:document.querySelector('#castFace')?.value}));
 console.error('REGISTRY VIEWER STATE',JSON.stringify(state));fs.writeFileSync('registry-viewer-qa/failure.json',JSON.stringify(state,null,2));throw e;
 }
 assert.match(await page.locator('#stats').textContent(),/シオン P131/);
 assert.match(await page.locator('#faceRegistryStatus').textContent(),/シオン P131/);
 assert.equal(await page.locator('#castFace').inputValue(),'shion');
 assert.match(await page.locator('#publishedFace-shion').textContent(),/P131/);
 assert.equal(await page.evaluate(()=>window.__glbViewerLoadError),null);
 assert.match(await page.locator('#stats').textContent(),/49メッシュ/);
 assert.equal(await page.locator('#clips option').count(),16);
 fs.mkdirSync('registry-viewer-qa',{recursive:true});
 console.log('PASS actual shared P131 loaded with 49 meshes and 15 clips');
 const frames=[];
 for(const angle of ['0','45','90','180']){
  const frame=await page.evaluate(a=>window.__faceRegistryTestFrame(a),angle);
  const r=Number(angle)*Math.PI/180;
  assert.ok(Math.abs(frame.camera[0]-5*Math.sin(r))<.001 && Math.abs(frame.camera[2]-5*Math.cos(r))<.001,'camera angle '+angle);
  assert.ok(frame.calls>0 && frame.triangles>0 && frame.width>0 && frame.height>0,'empty render '+angle);
  assert.equal(frame.contextLost,false);assert.equal(frame.glError,0);
  frames.push({angle,...frame});console.log('PASS deterministic WebGL frame',angle,JSON.stringify(frame));
 }
 fs.writeFileSync('registry-viewer-qa/frames.json',JSON.stringify(frames,null,2));
 const dl=page.waitForEvent('download',{timeout:90000});await page.locator('#batchFaceGlb').evaluate(b=>b.click());const d=await dl;await d.saveAs('registry-viewer-qa/download.glb');
 const hash=crypto.createHash('sha256').update(fs.readFileSync('registry-viewer-qa/download.glb')).digest('hex');assert.equal(hash,'80a8375ac8edf99987c8e46a25f83b7a903a358ff160bd1261ae6fa855a8d643');fs.unlinkSync('registry-viewer-qa/download.glb');
 console.log('PASS dynamic P131 exact GLB, direct Shion registration, 49 meshes, 15 clips, 4 views and download');
 }finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
