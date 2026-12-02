const {chromium}=require('playwright'), assert=require('node:assert/strict'), path=require('node:path'), fs=require('node:fs'), crypto=require('node:crypto');
(async()=>{const browser=await chromium.launch({headless:true,args:['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});try{
 const page=await browser.newPage({viewport:{width:411,height:850},acceptDownloads:true});
 page.on('pageerror',e=>console.error('PAGE',e.message));
 await page.route('https://cdn.jsdelivr.net/npm/three@0.160.1/**',r=>r.fulfill({path:path.resolve('node_modules/three',new URL(r.request().url()).pathname.split('/npm/three@0.160.1/')[1]),contentType:'application/javascript',headers:{'access-control-allow-origin':'*'}}));
 await page.goto('http://127.0.0.1:8791/glb-viewer.html?cast=shion',{waitUntil:'domcontentloaded'});
 await page.waitForFunction(()=>document.querySelector('#stats')?.textContent.includes('シオン P129')&&document.querySelector('#status')?.textContent.includes('読み込み完了'),{},{timeout:180000});
 assert.equal(await page.locator('#castFace').inputValue(),'shion');
 assert.match(await page.locator('#publishedShionP129').textContent(),/P129/);
 assert.equal(await page.evaluate(()=>window.__glbViewerLoadError),null);
 assert.match(await page.locator('#stats').textContent(),/42メッシュ/);
 assert.equal(await page.locator('#clips option').count(),16);
 fs.mkdirSync('p129-viewer-qa',{recursive:true});
 for(const angle of ['0','45','90','180']){await page.click('#angles [data-view="'+angle+'"]');await page.locator('#stage').screenshot({path:'p129-viewer-qa/'+angle+'.png'})}
 const dl=page.waitForEvent('download',{timeout:90000});await page.click('#batchFaceGlb');const d=await dl;await d.saveAs('p129-viewer-qa/download.glb');
 const hash=crypto.createHash('sha256').update(fs.readFileSync('p129-viewer-qa/download.glb')).digest('hex');assert.equal(hash,'4fbdd0dc95bacb5f700837552686fe462d8c92d40cada7691e105c8db0ccd913');fs.unlinkSync('p129-viewer-qa/download.glb');
 console.log('PASS shared P129 exact GLB, direct Shion registration, 42 meshes, 15 clips, 4 views and download');
 }finally{await browser.close()}})().catch(e=>{console.error(e);process.exit(1)});
