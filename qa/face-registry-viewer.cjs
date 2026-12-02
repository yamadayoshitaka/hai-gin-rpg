const {chromium}=require('playwright'), assert=require('node:assert/strict'), path=require('node:path'), fs=require('node:fs'), crypto=require('node:crypto');
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:411,height:850},acceptDownloads:true});
 page.on('pageerror',e=>console.error('PAGE',e.message));
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',r=>r.fulfill({path:path.resolve('node_modules/three',new URL(r.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/glb-viewer.html?cast=shion',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>document.querySelector('#stats')?.textContent.includes('シオン P131')&&document.querySelector('#status')?.textContent.includes('読み込み完了'),{},{timeout:180000});
 assert.equal(await page.locator('#castFace').inputValue(),'shion');
 assert.match(await page.locator('#publishedFace-shion').textContent(),/P131/);
 assert.equal(await page.evaluate(()=>window.__glbViewerLoadError),null);
 assert.match(await page.locator('#stats').textContent(),/49メッシュ/);
 assert.equal(await page.locator('#clips option').count(),16);
 fs.mkdirSync('registry-viewer-qa',{recursive:true});
 for(const angle of ['0','45','90','180']){await page.click('#angles [data-view="'+angle+'"]');await page.locator('#stage').screenshot({path:'registry-viewer-qa/'+angle+'.png'})}
 const dl=page.waitForEvent('download',{timeout:90000});await page.click('#batchFaceGlb');const d=await dl;await d.saveAs('registry-viewer-qa/download.glb');
 const hash=crypto.createHash('sha256').update(fs.readFileSync('registry-viewer-qa/download.glb')).digest('hex');assert.equal(hash,'80a8375ac8edf99987c8e46a25f83b7a903a358ff160bd1261ae6fa855a8d643');fs.unlinkSync('registry-viewer-qa/download.glb');
 console.log('PASS dynamic P131 exact GLB, direct Shion registration, 49 meshes, 15 clips, 4 views and download');
 }finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
